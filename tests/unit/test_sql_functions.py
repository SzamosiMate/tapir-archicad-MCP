import json
import math
import random
import time
from itertools import pairwise

import pytest
import shapely
from mcp.server.mcpserver.exceptions import ToolError

from tapir_archicad_mcp.results.query import run_query
from tapir_archicad_mcp.results.shapes import ShapeFunctions, Union, _read
from tapir_archicad_mcp.results.sql_functions import SIGNATURES


def rows(sql, limits=None, **tables):
    return tuple(run_query(tables or {"t": []}, sql, **(limits or {})).data["rows"])


def one(expression, **values):
    """The value of one expression over a table with a single row."""
    return rows(f"select {expression} as x from t", t=[values or {"a": 1}])[0]["x"]


# Text patterns


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("'W12-a' regexp '^W[0-9]+-'", 1),
        ("'AW12' regexp '^W'", 0),
        ("'Épület' regexp '(?i)^éP'", 1),
        ("null regexp 'a'", None),
        ("regexp_extract('REI 60', '[0-9]+')", "60"),
        ("regexp_extract('Conc. C25/30', 'C([0-9]+)/([0-9]+)')", "25"),
        ("regexp_extract('REI', '[0-9]+')", None),
        ("regexp_extract('b', '(a)|b')", None),
        ("regexp_extract(12.5, '^[0-9]+')", "12"),
        ("regexp_extract(null, 'a')", None),
        ("regexp_replace('A-101a', '[a-z]$', '')", "A-101"),
        ("regexp_replace('1-2-3', '([0-9])-', '\\1+')", "1+2+3"),
        ("regexp_replace('abc', 'x', 'y')", "abc"),
        ("regexp_replace('abc', 'a', null)", None),
    ],
)
def test_text_patterns(expression, expected):
    assert one(expression) == expected


def test_natural_sorting():
    names = [{"n": name} for name in ("Room 10", "Room 2", "Room 1")]
    ordered = rows("select n as value from t order by num(regexp_extract(n, '[0-9]+'))", t=names)
    assert ordered == ("Room 1", "Room 2", "Room 10")


def test_pattern_problems_are_named():
    with pytest.raises(ToolError, match=r"regexp: invalid pattern '\[a': .*position 2.*Tables and columns"):
        one("a regexp '[a'")
    with pytest.raises(ToolError, match=r"regexp_replace: invalid pattern 'a'"):
        one(r"regexp_replace('a', 'a', '\5')")


def test_the_agent_sees_the_pattern_second_everywhere():
    assert "x regexp pattern" in SIGNATURES
    assert not [signature for signature in SIGNATURES if signature.startswith("regexp(")]


def test_an_outer_column_in_the_order_of_a_subquery_is_explained():
    zones = [{"zone": "a", "x": 1}, {"zone": "b", "x": 5}]
    ordered = "select o.x, (select zone from z order by abs(z.x - o.x) limit 1) as zone from o"
    with pytest.raises(ToolError, match="no such column: o.x. If it is a column of the outer query.*group by"):
        rows(ordered, z=zones, o=[{"x": 4}])
    advised = "select o.x, z.zone, min(abs(z.x - o.x)) as distance from o join z group by o.row"
    assert rows(advised, z=zones, o=[{"x": 4}, {"x": 2}]) == (
        {"x": 4, "zone": "b", "distance": 1},
        {"x": 2, "zone": "a", "distance": 1},
    )
    with pytest.raises(ToolError) as other:
        rows("select y from z", z=zones)
    assert "outer query" not in str(other.value)


def test_slow_patterns_are_stopped():
    started = time.monotonic()
    with pytest.raises(ToolError, match="takes too long on one text"):
        one("a regexp '(a|aa)+$'", a="a" * 60 + "b")
    assert time.monotonic() - started < 5


def test_the_time_limit_also_counts_slow_functions(monkeypatch):
    """SQLite looks at the time only after thousands of steps, and each of them could be a slow call."""
    from tapir_archicad_mcp.results import sql_functions

    monkeypatch.setattr(sql_functions.regex, "search", lambda *_, **__: time.sleep(0.05))
    started = time.monotonic()
    with pytest.raises(ToolError, match="stopped after 0.3 seconds"):
        rows("select a regexp 'x' as x from t", {"max_seconds": 0.3}, t=[{"a": "a"}] * 200)
    assert time.monotonic() - started < 3


# Shapes


def points(*corners):
    return [{"x": x, "y": y} for x, y in corners]


def element(corners, arcs=(), holes=()):
    """The lists of an element, as columns of a row."""
    arcs = [{"begIndex": index, "endIndex": index + 1, "arcAngle": angle} for index, angle in arcs]
    values = {"points": points(*corners, corners[0]), "arcs": arcs, "holes": list(holes)}
    return {name: json.dumps(value) for name, value in values.items()}


def box(left, bottom, right, top, arcs=()):
    return element([(left, bottom), (right, bottom), (right, top), (left, top)], arcs)


def hole(ring):
    return {"polygonOutline": json.loads(ring["points"]), "polygonArcs": json.loads(ring["arcs"])}


def shape(ring):
    return ShapeFunctions().outline(ring["points"], ring["arcs"], ring["holes"])


def corners_and_arcs(text):
    return [
        [(len(ring["polygonOutline"]) - 1, len(ring["polygonArcs"])) for ring in (piece, *piece["holes"])]
        for piece in json.loads(text)
    ]


OUTLINE = "outline(points, arcs, holes)"
BOW = box(0, 0, 10, 6, [(1, math.pi / 2)])
DISC = element([(3, 3), (-3, 3)], [(0, math.pi), (1, math.pi)])


@pytest.mark.parametrize(
    ("ring", "area"),
    [
        (box(0, 0, 10, 6), 60),
        # The areas Archicad reports for these two slabs.
        (box(500, 500, 510, 506, [(1, 1.5707963)]), 65.139921739),
        (box(500, 500, 510, 506, [(1, -0.8)]), 57.545051471),
        (DISC, 9 * math.pi),
        (element([(-10, -10), (10, -10), (10, 10), (-10, 10)], holes=[hole(DISC)]), 400 - 9 * math.pi),
    ],
)
def test_areas(ring, area):
    assert one(f"st_area({OUTLINE})", **ring) == pytest.approx(area, rel=1e-4)


def test_arcs_and_holes_are_optional_and_may_have_the_old_name():
    ring = box(0, 0, 10, 6)
    assert one("st_area(outline(points, null, null))", **ring) == 60
    old = json.dumps([{"polygonCoordinates": points((1, 1), (2, 1), (2, 2), (1, 2))}])
    assert one("st_area(outline(points, null, old))", **ring, old=old) == 59


def test_points_in_shapes_and_distances():
    zones = [{"name": "bow"} | BOW, {"name": "far"} | box(20, 0, 25, 6)]
    places = [{"x": x, "y": y} for x, y in ((1, 1), (10.5, 3), (12, 3), (21, 5))]
    inside = f"select p.row as p, z.name from p left join z on st_contains({OUTLINE}, p.x, p.y) order by p.row"
    assert rows(inside, p=places, z=zones) == (
        {"p": 0, "name": "bow"},
        {"p": 1, "name": "bow"},
        {"p": 2, "name": None},
        {"p": 3, "name": "far"},
    )
    nearest = f"select z.name as value from z order by st_distance({OUTLINE}, 13, 3) limit 1"
    assert rows(nearest, z=zones) == ("bow",)
    between = "select st_distance(outline(a.points, null, null), outline(b.points, null, null)) as value from a, b"
    assert rows(between, a=[box(0, 0, 1, 1)], b=[box(3, 0, 4, 1)]) == (2,)


@pytest.mark.parametrize(
    ("function", "a", "b", "expected"),
    [
        ("union", BOW, box(2, -1, 3, 0.1), [[(8, 1)]]),
        # A cut goes through the arc, so two arcs are left.
        ("union", BOW, box(9, 2.5, 13, 3.5), [[(8, 2)]]),
        ("difference", BOW, box(9, 2.5, 13, 3.5), [[(8, 2)]]),
        ("intersection", BOW, box(5, -1, 20, 2), [[(4, 1)]]),
        ("difference", box(0, 0, 10, 6, [(1, -0.8)]), box(8, 1, 20, 2), [[(8, 2)]]),
        # Tapir refuses a ring with fewer than three corners.
        ("difference", DISC, box(-9, 2.8, 9, 3.2), [[(3, 2)], [(3, 2)]]),
        ("difference", box(-10, -10, 10, 10), DISC, [[(4, 0), (3, 3)]]),
        # Neighbours lose their shared edge, straight or curved.
        ("union", box(0, 0, 5, 5), box(5, 0, 9, 5), [[(4, 0)]]),
        ("union", BOW, box(10, 0, 20, 6, [(3, -math.pi / 2)]), [[(4, 0)]]),
        ("union", BOW, box(20, 0, 25, 6), [[(4, 1)], [(4, 0)]]),
    ],
)
def test_results_have_real_arcs_and_no_needless_corners(function, a, b, expected):
    a, b = shape(a), shape(b)
    if function == "union":
        result = rows("select st_union(s) as value from t", t=[{"s": a}, {"s": b}])[0]
    else:
        result = one(f"st_{function}(a, b)", a=a, b=b)
    assert sorted(corners_and_arcs(result)) == sorted(expected)


def turned(ring, angle, x, y):
    def turn(point):
        return {
            "x": point["x"] * math.cos(angle) - point["y"] * math.sin(angle) + x,
            "y": point["x"] * math.sin(angle) + point["y"] * math.cos(angle) + y,
        }

    return ring | {"points": json.dumps([turn(point) for point in json.loads(ring["points"])])}


def test_random_results_stay_close_to_the_exact_shape():
    pick = random.Random(4)

    def ring():
        width, height = pick.uniform(1, 30), pick.uniform(1, 30)
        arcs = [(index, pick.uniform(-1, 3)) for index in range(4) if pick.random() < 0.4]
        return box(0, 0, width, height, arcs)

    # Coordinates of a national grid are the largest that are common.
    for home in (0, 650_000):
        tested = 0
        while tested < 150:
            a = shape(turned(ring(), pick.uniform(0, 6), home, home))
            b = shape(turned(ring(), pick.uniform(0, 6), home + pick.uniform(-15, 15), home + pick.uniform(-15, 15)))
            if a is None or b is None:
                continue
            tested += 1
            for name in ("intersection", "difference"):
                result = getattr(ShapeFunctions(), name)(a, b)
                exact = getattr(shapely, name)(_read(a).geometry, _read(b).geometry)
                if result is None:
                    assert exact.area < 1e-6
                    continue
                geometry = _read(result).geometry
                assert geometry.is_valid
                assert geometry.symmetric_difference(exact).area <= 3e-4 * exact.length
                assert all(count <= 16 for piece in corners_and_arcs(result) for count, _ in piece)


@pytest.mark.parametrize("home", [0, 650_000])
def test_turned_neighbours_merge_cleanly(home):
    pick = random.Random(1)
    for bend in [0, *(pick.uniform(0.3, 2.5) for _ in range(100))]:
        angle, union = pick.uniform(0, 6), Union()
        union.step(shape(turned(box(0, 0, 10, 6, [(1, bend)]), angle, home, home)))
        union.step(shape(turned(box(10, 0, 20, 6, [(3, -bend)]), angle, home, home)))
        assert corners_and_arcs(union.finalize()) == [[(4, 0)]]


@pytest.mark.parametrize("home", [0, 650_000])
def test_an_arc_that_neighbours_divide_differently_leaves_no_gaps(home):
    pick = random.Random(1)
    for _ in range(25):
        radius, angle, turn = pick.uniform(1, 30), pick.uniform(0.3, 2.9), pick.uniform(0, 6)

        def at(share, distance=radius, angle=angle):
            return distance * math.cos(angle * share), distance * math.sin(angle * share)

        def placed(ring, turn=turn):
            return shape(turned(ring, turn, home, home))

        # A round room, and rooms around it that each have a part of its arc.
        middle = placed(element([(0, 0), at(0), at(1)], [(1, angle)]))
        cuts = [0, *sorted(pick.uniform(0.05, 0.95) for _ in range(pick.randint(1, 3))), 1]
        around = [
            placed(
                element(
                    [at(a), at(a, 2 * radius), at(b, 2 * radius), at(b)],
                    [(1, angle * (b - a)), (3, -angle * (b - a))],
                )
            )
            for a, b in pairwise(cuts)
        ]
        union = Union()
        for part in (middle, *around):
            union.step(part)
            if part != middle:
                assert ShapeFunctions().intersection(middle, part) is None
                assert corners_and_arcs(ShapeFunctions().difference(middle, part)) == [[(3, 1)]]
        assert corners_and_arcs(union.finalize()) == [[(3, 1)]]


def test_small_holes_and_narrow_pieces_are_kept():
    wall, slot = shape(box(0, 0, 10, 0.3)), shape(box(1, 0.1, 9, 0.101))
    assert corners_and_arcs(one("st_difference(a, b)", a=wall, b=slot)) == [[(4, 0), (4, 0)]]
    assert corners_and_arcs(one("st_intersection(a, b)", a=wall, b=slot)) == [[(4, 0)]]


def test_null_means_no_shape():
    assert one("st_area(outline(null, null, null))") is None
    crossing = json.dumps(points((0, 0), (1, 1), (1, 0), (0, 1)))
    assert one("outline(points, null, null)", points=crossing) is None
    assert one("outline(points, null, null)", points="[]") is None
    square, neighbour, far = (shape(box(left, 0, left + 1, 1)) for left in (0, 1, 5))
    assert one("st_intersection(a, b)", a=square, b=neighbour) is None
    assert one("st_intersection(a, b)", a=square, b=far) is None
    assert one("st_difference(a, a)", a=square) is None
    # Nothing is cut away.
    assert one("st_difference(a, null)", a=square) == one("st_difference(a, b)", a=square, b=far) == square
    assert rows("select st_union(null) as value from t", t=[{"a": 1}]) == (None,)
    assert one("st_contains(a, null, 1)", a=square) is None


@pytest.mark.parametrize(
    ("expression", "message"),
    [
        ("st_area(points)", "st_area: not a shape. Make one with outline"),
        ("st_area('text')", "st_area: not a shape. Make one with outline"),
        ("st_union(points)", "st_union: not a shape. Make one with outline"),
        ("outline('text', null, null)", "outline: expected the lists of an element"),
        ("outline(points, points, null)", "outline: expected the lists of an element"),
        ('outline(points, \'[{"begIndex": 9, "arcAngle": 1}]\', null)', "outline: expected the lists"),
        ("outline(points)", "wrong number of arguments"),
    ],
)
def test_wrong_arguments_say_what_is_expected(expression, message):
    with pytest.raises(ToolError, match=message.replace("(", r"\(")):
        one(expression, **box(0, 0, 1, 1))


@pytest.mark.parametrize("cutter", [None, shape(box(5, 0, 6, 1)), shape(box(0.5, 0, 6, 1))])
def test_a_difference_is_always_a_list_of_pieces(cutter):
    piece = json.dumps(json.loads(shape(box(0, 0, 1, 1)))[0])
    assert len(json.loads(one("st_difference(a, b)", a=piece, b=cutter))) == 1


def test_a_single_piece_is_a_shape_too():
    merged = f"select st_union({OUTLINE}) as shape from t"
    areas = rows(
        f"select st_area(piece.value) as value from ({merged}) s, json_each(s.shape) piece",
        t=[box(0, 0, 1, 1), box(5, 5, 7, 7)],
    )
    assert sorted(areas) == pytest.approx([1, 4])


def test_a_result_becomes_the_fields_of_a_command():
    pieces = f"with s as (select st_union({OUTLINE}) as s from t) select json_extract(value, '$.polygonOutline')"
    slabs = rows(
        f"{pieces} as `polygonCoordinates[]`, json_extract(value, '$.polygonArcs') as `polygonArcs[]`, "
        "json_extract(value, '$.holes') as `holes[]` from s, json_each(s)",
        t=[box(0, 0, 4, 4), box(4, 0, 8, 4), box(20, 0, 25, 6)],
    )
    assert sorted(max(point["x"] for point in slab["polygonCoordinates"]) for slab in slabs) == [8, 25]
    assert all(slab["polygonArcs"] == slab["holes"] == [] for slab in slabs)


def test_many_points_and_zones_are_fast():
    zones = [box(8 * (n % 20), 8 * (n // 20), 8 * (n % 20) + 7, 8 * (n // 20) + 7, [(1, 0.5)]) for n in range(200)]
    pick = random.Random(1)
    places = [{"x": pick.uniform(0, 160), "y": pick.uniform(0, 80)} for _ in range(2000)]
    started = time.monotonic()
    found = rows(f"select p.row from p join z on st_contains({OUTLINE}, p.x, p.y)", p=places, z=zones)
    assert 1400 < len(found) < 2000
    assert time.monotonic() - started < 10
