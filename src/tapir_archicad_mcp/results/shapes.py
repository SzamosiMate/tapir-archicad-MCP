"""Shapes in SQL, calculated by Shapely.

A shape is JSON text in the form Archicad uses: a list of pieces, each with polygonOutline, polygonArcs and holes.
Shapely only knows straight lines. Arcs are therefore split into short lines before a calculation, and every result
gets its arcs back: a line belongs to an arc if it lies on the circle of an arc that went in.
"""

import json
import math
from collections.abc import Callable, Iterable
from functools import lru_cache
from itertools import pairwise
from typing import Any, NamedTuple

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

# All in metres. The short lines are never further than this from their arc.
_DEVIATION = 1e-4
# Points closer than this are the same.
_SAME = 1e-6
# Results are rounded to this grid. Without it, neighbours that share a turned edge may not merge.
_GRID = 1e-7
_CACHED = 10_000

Point = tuple[float, float]


class Circle(NamedTuple):
    x: float
    y: float
    radius: float

    def point(self, angle: float) -> Point:
        return self.x + self.radius * math.cos(angle), self.y + self.radius * math.sin(angle)

    def angle(self, point: Point) -> float:
        return math.atan2(point[1] - self.y, point[0] - self.x)


class Edge(NamedTuple):
    """From this point to the next one of a closed ring. A straight edge has no arc angle."""

    start: Point
    arc: float = 0


class Shape(NamedTuple):
    geometry: BaseGeometry
    circles: list[Circle]
    bounds: tuple[float, float, float, float]


class ShapeFunctions:
    """The functions of one query. Each different shape is converted once, however many rows use it."""

    def __init__(self) -> None:
        self.outline = lru_cache(_CACHED)(_outline)
        self._read = lru_cache(_CACHED)(_read)

    def area(self, shape: str | None) -> float | None:
        return None if shape is None else self._read(shape).geometry.area

    def contains(self, shape: str | None, x: float | None, y: float | None) -> bool | None:
        if shape is None or x is None or y is None:
            return None
        geometry, _, (left, bottom, right, top) = self._read(shape)
        return left <= x <= right and bottom <= y <= top and bool(shapely.contains_xy(geometry, x, y))

    def distance_to_point(self, shape: str | None, x: float | None, y: float | None) -> float | None:
        if shape is None or x is None or y is None:
            return None
        return self._read(shape).geometry.distance(shapely.Point(x, y))

    def distance(self, a: str | None, b: str | None) -> float | None:
        return None if a is None or b is None else self._read(a).geometry.distance(self._read(b).geometry)

    def intersection(self, a: str | None, b: str | None) -> str | None:
        if a is None or b is None:
            return None
        first, second = self._read(a), self._read(b)
        return _combine(shapely.intersection, first, second) if _boxes_meet(first, second) else None

    def difference(self, a: str | None, b: str | None) -> str | None:
        if a is None:
            return None
        if b is not None:
            first, second = self._read(a), self._read(b)
            if _boxes_meet(first, second):
                return _combine(shapely.difference, first, second)
        # Nothing to cut. A single piece still becomes a list, as in every other result.
        return f"[{a}]" if a.lstrip().startswith("{") else a


class Union:
    """Merges the shapes of a group of rows."""

    def __init__(self) -> None:
        self.shapes: dict[str, None] = {}

    def step(self, shape: str | None) -> None:
        if shape is not None:
            self.shapes[shape] = None

    def finalize(self) -> str | None:
        shapes = [_read(shape) for shape in self.shapes]
        merged = shapely.union_all([shape.geometry for shape in shapes], grid_size=_GRID)
        return _write(merged, [circle for shape in shapes for circle in shape.circles])


def _boxes_meet(a: Shape, b: Shape) -> bool:
    (left, bottom, right, top), (left2, bottom2, right2, top2) = a.bounds, b.bounds
    return left <= right2 and left2 <= right and bottom <= top2 and bottom2 <= top


def _combine(operation: Callable, a: Shape, b: Shape) -> str | None:
    return _write(operation(a.geometry, b.geometry, grid_size=_GRID), a.circles + b.circles)


# From Archicad's lists to Shapely.


def _outline(points: str | None, arcs: str | None, holes: str | None) -> str | None:
    """A shape from the lists of an element. Null for an outline without an area, or one that crosses itself."""
    if points is None:
        return None
    try:
        piece = _piece(json.loads(points), json.loads(arcs or "[]"))
        # Hole lists have either name, depending on the command.
        piece["holes"] = [
            _piece(hole.get("polygonOutline") or hole["polygonCoordinates"], hole.get("polygonArcs") or [])
            for hole in json.loads(holes or "[]")
        ]
        geometry = _polygon(piece, [])
    except (ValueError, TypeError, KeyError, IndexError, AttributeError):
        raise ValueError(
            "expected the lists of an element as Archicad returns them: the points of the outline, its arcs and its "
            "holes. Give null for arcs or holes the element does not have"
        ) from None
    return json.dumps([piece]) if geometry is not None and geometry.is_valid and geometry.area > 0 else None


def _piece(points: list[dict], arcs: list[dict]) -> dict[str, Any]:
    ring = [{"x": point["x"], "y": point["y"]} for point in points]
    if len(ring) > 1 and ring[0] != ring[-1]:
        ring.append(ring[0])
    if any(not 0 <= arc["begIndex"] < len(ring) - 1 or abs(arc["arcAngle"]) >= math.tau for arc in arcs):
        raise ValueError
    return {"polygonOutline": ring, "polygonArcs": arcs}


def _read(text: str) -> Shape:
    circles: list[Circle] = []
    try:
        pieces = json.loads(text)
        # A single piece, as json_each takes it out of a shape, is a shape too.
        pieces = [pieces] if isinstance(pieces, dict) else pieces
        geometry = shapely.union_all([_polygon(piece, circles) for piece in pieces])
    except (ValueError, TypeError, KeyError, AttributeError):
        raise ValueError("not a shape. Make one with outline(points, arcs, holes)") from None
    shapely.prepare(geometry)
    return Shape(geometry, circles, geometry.bounds)


def _polygon(piece: dict[str, Any], circles: list[Circle]) -> shapely.Polygon | None:
    outer, *holes = (_sample(ring, circles) for ring in (piece, *piece["holes"]))
    # Shapely needs four points for a ring, of which the last repeats the first.
    return shapely.Polygon(outer, holes) if min(map(len, (outer, *holes))) >= 4 else None


def _sample(ring: dict[str, Any], circles: list[Circle]) -> list[Point]:
    corners = [(point["x"], point["y"]) for point in ring["polygonOutline"]]
    angles = {arc["begIndex"]: arc["arcAngle"] for arc in ring["polygonArcs"]}
    points = []
    for index, (start, end) in enumerate(pairwise(corners)):
        points.append(start)
        angle = angles.get(index)
        if not angle or start == end:
            continue
        circle = _circle(start, end, angle)
        circles.append(circle)
        step = 4 * math.asin(math.sqrt(min(1, _DEVIATION / (2 * circle.radius))))
        # Two lines at least, because a single one would not be recognised as an arc.
        count = max(2, math.ceil(abs(angle) / step))
        first = circle.angle(start)
        points += [circle.point(first + angle * n / count) for n in range(1, count)]
    return [*points, corners[0]] if points else []


def _circle(start: Point, end: Point, angle: float) -> Circle:
    slope = 1 / math.tan(angle / 2)
    x = (start[0] + end[0] - slope * (end[1] - start[1])) / 2
    y = (start[1] + end[1] + slope * (end[0] - start[0])) / 2
    return Circle(x, y, math.dist((x, y), start))


# From Shapely back to Archicad's lists.


def _write(geometry: BaseGeometry, circles: Iterable[Circle]) -> str | None:
    """The polygons of a result. Null if there are none, for example where two shapes only touch."""
    different = list({tuple(round(value, 5) for value in circle): circle for circle in circles}.values())
    pieces = [
        _ring_lists(polygon.exterior, different)
        | {"holes": [_ring_lists(hole, different) for hole in polygon.interiors if not _is_gap(shapely.Polygon(hole))]}
        for polygon in shapely.get_parts(geometry)
        if polygon.geom_type == "Polygon" and not _is_gap(polygon)
    ]
    return json.dumps(pieces) if pieces else None


def _is_gap(polygon: shapely.Polygon) -> bool:
    """Neighbours can divide the arc they share differently. Their short lines then have thin gaps and overlaps between
    them, narrower than the deviation. Twice the area divided by the length around it is the average width."""
    return 2 * polygon.area <= _DEVIATION * polygon.length


def _ring_lists(ring: shapely.LinearRing, circles: list[Circle]) -> dict[str, Any]:
    edges = _three_corners(_remove_needless_corners(_restore_arcs(ring, circles)))
    corners = [{"x": x, "y": y} for (x, y), _ in edges]
    arcs = [
        {"begIndex": index, "endIndex": index + 1, "arcAngle": edge.arc} for index, edge in enumerate(edges) if edge.arc
    ]
    return {"polygonOutline": [*corners, corners[0]], "polygonArcs": arcs}


def _restore_arcs(ring: shapely.LinearRing, circles: list[Circle]) -> list[Edge]:
    """Neighbouring lines on the same circle become one arc."""
    coordinates = shapely.get_coordinates(ring)[:-1]
    circles = _within_reach(ring, circles)
    points: list[Point] = [(x, y) for x, y in coordinates.tolist()]
    count = len(points)
    on = _circle_of_each_line(coordinates, circles)
    # Start where something changes, so that no arc is split by the start of the ring.
    start = next((index for index in range(count) if on[index] < 0 or on[index] != on[index - 1]), None)
    whole_circle = start is None
    points, on = points[start:] + points[:start], on[start:] + on[:start]
    edges, index = [], 0
    while index < count:
        end = index + 1
        if on[index] >= 0:
            # Archicad has no arc of a full circle, so it becomes two.
            limit = count // 2 if whole_circle and index == 0 else count
            while end < limit and on[end] == on[index]:
                end += 1
        # A single line is as good as its arc.
        angle = 0.0
        if end - index > 1:
            circle = circles[on[index]]
            angles = [circle.angle(points[n % count]) for n in range(index, end + 1)]
            angle = sum((b - a + math.pi) % math.tau - math.pi for a, b in pairwise(angles))
        edges.append(Edge(points[index], angle))
        index = end
    return edges


def _within_reach(ring: shapely.LinearRing, circles: list[Circle]) -> list[Circle]:
    """A union can have thousands of pieces and arcs, and most of them are far apart."""
    if not circles:
        return []
    left, bottom, right, top = ring.bounds
    x, y, radius = np.array(circles).T
    across = np.maximum(np.maximum(left - x, x - right), 0)
    along = np.maximum(np.maximum(bottom - y, y - top), 0)
    return [circles[index] for index in np.flatnonzero(np.hypot(across, along) <= radius + _DEVIATION)]


def _circle_of_each_line(points: np.ndarray, circles: list[Circle]) -> list[int]:
    """The circle that both ends and the middle of a line lie on, or -1."""
    ends = np.roll(points, -1, axis=0)
    found = np.full(len(points), -1)
    for index, circle in enumerate(circles):

        def on_circle(places: np.ndarray, circle: Circle = circle) -> np.ndarray:
            distances = np.hypot(places[:, 0] - circle.x, places[:, 1] - circle.y)
            return np.abs(distances - circle.radius) <= _DEVIATION + 3 * _SAME

        starts_on = on_circle(points)
        if starts_on.any():
            both = starts_on & np.roll(starts_on, -1) & on_circle((points + ends) / 2)
            found[both & (found < 0)] = index
    return found.tolist()


def _remove_needless_corners(edges: list[Edge]) -> list[Edge]:
    """Drop corners in the middle of a straight line, and corners that repeat the previous one."""
    index = 0
    while index < len(edges) and len(edges) > 2:
        before, here, after = edges[index - 1], edges[index], edges[(index + 1) % len(edges)]
        if not before.arc and (
            math.dist(before.start, here.start) < _SAME
            or (not here.arc and _distance_to_line(here.start, before.start, after.start) < _SAME)
        ):
            edges[index - 1] = Edge(before.start, here.arc)
            del edges[index]
            index = max(0, index - 1)
        else:
            index += 1
    return edges


def _distance_to_line(point: Point, start: Point, end: Point) -> float:
    length = math.dist(start, end)
    if not length:
        return math.inf
    across = (point[0] - start[0]) * (end[1] - start[1]) - (point[1] - start[1]) * (end[0] - start[0])
    return abs(across) / length


def _three_corners(edges: list[Edge]) -> list[Edge]:
    """Tapir refuses a ring with fewer, such as a circle, so the longest arc is halved."""
    while len(edges) < 3 and any(edge.arc for edge in edges):
        index = max(range(len(edges)), key=lambda n: abs(edges[n].arc))
        start, angle = edges[index]
        circle = _circle(start, edges[(index + 1) % len(edges)].start, angle)
        middle = circle.point(circle.angle(start) + angle / 2)
        edges[index : index + 1] = [Edge(start, angle / 2), Edge(middle, angle / 2)]
    return edges
