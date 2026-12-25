"""Build a test building in an open Archicad project, and know everything about it.

    uv run python tests/agents/building.py build --port 19725
    uv run python tests/agents/building.py clean --port 19725

Nothing is saved in Archicad, so this also works without a license. Every element has an ID starting with "K-", and
the elements that are already in the project stay as they are. `clean` deletes only what `build` made. What was made,
and the right answers of all tasks, are in .tmp/agent-tests/building.json.

The building is made to punish shortcuts:
- It is turned by 17 degrees, so comparing coordinates with a room's left, right, bottom and top gives wrong answers.
- The storeys have the same plan, so a point must be compared with the rooms of its own storey.
- Rooms have curved walls, a round atrium and a missing corner, and equipment stands in all of these places.
- Texts are as messy as in real projects: "REI 60", "ei-30", "0,75 kW", "750 W", and some are missing.
"""

import argparse
import json
import math
import random
import sys
from itertools import combinations
from pathlib import Path

import shapely
from multiconn_archicad import ConnHeader, Port

STATE = Path(__file__).parents[2] / ".tmp" / "agent-tests"
GROUP = "K Building"
STOREYS = (0, 1, 2)
STOREY_HEIGHT = 3.0
ORIGIN, TURN = (100.0, 100.0), math.radians(17)
# Any small library part will do. Its name depends on the language of Archicad.
LIBRARY_PARTS = ("Kocka", "Cube", "Würfel", "Cubo", "Kostka")


# Geometry. Rings are written in the building's own coordinates and turned when they are created.


def place(x, y):
    c, s = math.cos(TURN), math.sin(TURN)
    return {"x": ORIGIN[0] + x * c - y * s, "y": ORIGIN[1] + x * s + y * c}


def box(left, bottom, right, top, arcs=None):
    return {"points": [(left, bottom), (right, bottom), (right, top), (left, top)], "arcs": arcs or {}, "holes": []}


def disc(x, y, radius):
    corners = [(x + radius * math.cos(a), y + radius * math.sin(a)) for a in (0, math.tau / 3, 2 * math.tau / 3)]
    return {"points": corners, "arcs": dict.fromkeys(range(3), math.tau / 3), "holes": []}


def exact(ring):
    """The same shape for the answer key, with arcs in steps of a hundredth of a degree."""

    def line(ring):
        points = []
        for index, start in enumerate(ring["points"]):
            points.append(start)
            angle = ring["arcs"].get(index)
            if angle is None:
                continue
            end = ring["points"][(index + 1) % len(ring["points"])]
            slope = 1 / math.tan(angle / 2)
            x = (start[0] + end[0] - slope * (end[1] - start[1])) / 2
            y = (start[1] + end[1] + slope * (end[0] - start[0])) / 2
            count = math.ceil(abs(angle) / math.radians(0.01))
            for step in range(1, count):
                c, s = math.cos(angle * step / count), math.sin(angle * step / count)
                dx, dy = start[0] - x, start[1] - y
                points.append((x + dx * c - dy * s, y + dx * s + dy * c))
        return points

    return shapely.Polygon(line(ring), [line(hole) for hole in ring["holes"]])


def lists(ring, points="polygonCoordinates", arcs="polygonArcs"):
    """A ring as the create commands expect it."""
    result = {
        points: [place(*point) for point in ring["points"]],
        arcs: [
            {"begIndex": index, "endIndex": index + 1, "arcAngle": angle}
            for index, angle in sorted(ring["arcs"].items())
        ],
    }
    if ring["holes"]:
        result["holes"] = [lists(hole) for hole in ring["holes"]]
    return result


# The building.


def rooms(storey):
    curved = {5: {1: 1.2}, 2: {0: -0.8}, 8: {2: 1.0}, 12: {1: math.pi}}
    plan = {
        1: ("Tanterem", box(0.1, 0.1, 7.9, 7.9)),
        2: ("Előadó", box(8.1, 0.1, 15.9, 7.9, curved[2])),
        "3a": ("Öltöző", box(16.1, 0.1, 19.9, 7.9)),
        "3b": ("Öltöző", box(20.1, 0.1, 23.9, 7.9)),
        4: ("Iroda", box(24.1, 0.1, 31.9, 7.9)),
        5: ("Étkező", box(32.1, 0.1, 39.9, 7.9, curved[5])),
        6: ("Aula", box(0.1, 11.1, 7.9, 18.9) | {"holes": [disc(4, 15, 1.2)]}),
        7: (
            "Raktár",
            {"points": [(8.1, 11.1), (15.9, 11.1), (15.9, 15.9), (12.9, 15.9), (12.9, 18.9), (8.1, 18.9)]}
            | {"arcs": {}, "holes": []},
        ),
        8: ("Könyvtár", box(16.1, 11.1, 23.9, 18.9, curved[8])),
        9: ("Labor", box(24.1, 11.1, 31.9, 18.9)),
        10: ("Gépészet", box(32.1, 11.1, 39.9, 18.9)),
        12: ("Folyosó", box(0.1, 8.1, 39.9, 10.9, curved[12])),
    }
    result = {}
    for number, (name, ring) in plan.items():
        text = str(number)
        digits, letter = text.rstrip("ab"), text[len(text.rstrip("ab")) :]
        result[f"K{storey}.{int(digits):02d}{letter}"] = {"name": name, "ring": ring, "storey": storey}
    return result


def compartments(storey):
    first, second = 18 + 3 * storey - 3, 30 - 2 * storey + 2
    return {
        f"K-FC-{storey}-1": box(-1, -1, first, 21),
        # Neighbours share a curved edge.
        f"K-FC-{storey}-2": box(first, -1, second, 21, {1: 0.3}),
        f"K-FC-{storey}-3": box(second, -1, 45, 21, {3: -0.3}),
    }


def shafts(storey):
    move = {0: 2.5, 1: 0, 2: -2}[storey]
    return {
        f"K-SH-{storey}-a": box(4 + move, 3, 5.5 + move, 4.5),
        f"K-SH-{storey}-b": box(5 + move, 4, 6.5 + move, 5),
        f"K-SH-{storey}-c": disc(20 + move, 15, 0.8),
        f"K-SH-{storey}-d": box(40.5, 9 + move, 43, 10.5 + move),
        f"K-SH-{storey}-e": box(50, 5, 51, 6),
    }


def floor_slab():
    return box(-0.3, -0.3, 40, 19.3, {1: 0.5})


def finishes(storey):
    """Slabs. On storey 0 neighbours touch, on storey 1 they cover the rooms in different ways."""
    if storey == 0:
        return [
            ("Tile", box(0, 0, 8, 8)),
            ("Tile", box(8, 0, 16, 8, {1: 0.7})),
            ("Tile", box(16, 0, 24, 8, {3: -0.7})),
            ("Tile", box(32, 11, 40, 19, {1: 0.9})),
            ("Parquet", box(0, 11, 8, 19)),
            ("Parquet", box(8, 11, 16, 19)),
            ("Parquet", box(30, 8, 40, 11, {1: math.pi})),
        ]
    if storey == 1:
        return [
            ("Tile", box(0, 0, 8, 8)),
            ("Tile", box(8, -1.8, 12, 8)),
            ("Parquet", box(12, -1.8, 16, 8)),
            ("Tile", box(16, 0, 18.4, 8)),
            ("Carpet", box(24, 0, 32, 8)),
            ("Tile", box(32, 0, 40, 8)),
            ("Parquet", box(0, 11, 8, 19)),
            ("Tile", box(8, 11, 12, 19)),
            ("Carpet", box(16, 11, 24, 19)),
            ("Tile", box(24, 11, 40, 19)),
        ]
    return []


FIRE = [("REI 60", 60), ("EI30", 30), ("REI-90", 90), ("rei 120 M", 120), ("EN 13501-2: EI 60", 60), ("ei-30", 30)]
FIRE += [("Fire wall, REI 90", 90), ("EI 30 C3", 30), (None, None), ("nincs", None)]


def walls(storey):
    lines = [((8 * i, y), (8 * i + 8, y)) for y in (0, 19) for i in range(5)]
    # Walls along the corridor leave a door open.
    lines += [((8 * i + 1.1 + 0.1 * i, y), (8 * i + 8, y)) for y in (8, 11) for i in range(5)]
    return lines + [((8 * i, low), (8 * i, high)) for low, high in ((0, 8), (11, 19)) for i in range(6)]


POWER = [
    ("1.5 kW", 1.5),
    ("750 W", 0.75),
    ("0,75 kW", 0.75),
    ("2 kW", 2),
    ("120W", 0.12),
    ("3,2 kW", 3.2),
    ("60 W", 0.06),
]
BAD_CODES = ["ahu-1/EG/0012", "AHU1/EG/0013", "FAN-2/01/12", "PMP-3/03/0044", "FCU-1/02/00451", "FAN-1/ EG/0007"]
BAD_CODES += ["AHU-1/EG/0O19", "PMP-2-01-0033", "FCUX-1/02/0051", "FAN-1/EG/0061 (old)"]


def equipment(pick):
    """Equipment in every room, some of it where only the exact outline tells in which room, and some in none."""
    items = []
    counts = [9, 14, 5, 6, 11, 12, 13, 7, 16, 8, 10, 4]
    # Between the straight line and the arc of a curved wall.
    in_curve = {5: [(40.6, 3.0), (40.9, 4.6)], 8: [(19.0, 19.3), (21.2, 19.4)], 12: [(40.7, 9.3)]}
    outside = {
        "in the inward curve": [(12.0, 0.45), (11.2, 0.35)],
        "in the atrium": [(4.2, 15.3), (3.4, 14.6)],
        "in the missing corner": [(14.6, 17.6)],
        "outdoors": [(-2.0, 5.0), (26.5, 21.0), (43.0, 16.0)],
    }
    for storey in STOREYS:
        names = rooms(storey)
        for position, (number, room) in enumerate(names.items()):
            shape = exact(room["ring"]).buffer(-0.2)
            room_number = int(number.split(".")[1].rstrip("ab"))
            places = list(in_curve.get(room_number, []))
            left, bottom, right, top = shape.bounds
            while len(places) < counts[(position + 5 * storey) % len(counts)]:
                point = (pick.uniform(left, right), pick.uniform(bottom, top))
                if shape.contains(shapely.Point(point)):
                    places.append(point)
            items += [{"storey": storey, "at": place_, "room": number} for place_ in places]
        items += [{"storey": storey, "at": place_, "room": None} for group in outside.values() for place_ in group]
    pick.shuffle(items)
    bad = dict(zip(pick.sample(range(len(items)), len(BAD_CODES)), BAD_CODES, strict=True))
    missing = set(pick.sample([n for n in range(len(items)) if n not in bad], 5))
    for number, item in enumerate(items):
        kind = pick.choice(["AHU", "FAN", "PMP", "FCU"])
        floor = ("EG", "01", "02")[item["storey"]]
        item["id"] = f"K-E{number + 1:03d}"
        item["code"] = (
            None if number in missing else bad.get(number, f"{kind}-{pick.randint(1, 4)}/{floor}/{number:04d}")
        )
        item["bad"] = number in bad
        item["power"], item["kw"] = pick.choice(POWER)
    return items


# The right answers.


def nearest_room(storey, at):
    distances = sorted((exact(room["ring"]).distance(shapely.Point(at)), n) for n, room in rooms(storey).items())
    assert distances[1][0] - distances[0][0] > 0.1, (at, distances[:2])
    return distances[0]


def answers(wall_rows, items):
    shapes = {storey: {n: exact(room["ring"]) for n, room in rooms(storey).items()} for storey in STOREYS}
    for item in items:
        inside = [n for n, shape in shapes[item["storey"]].items() if shape.contains(shapely.Point(item["at"]))]
        assert inside == ([item["room"]] if item["room"] else []), item

    fire = {}
    for wall in wall_rows:
        entry = fire.setdefault(str(wall["minutes"]), {"walls": 0, "length": 0})
        entry["walls"] += 1
        entry["length"] += math.dist(*wall["line"])

    busiest = {}
    for storey in STOREYS:
        found = {}
        for item in items:
            if item["storey"] == storey and item["room"]:
                found.setdefault(item["room"], []).append(item["kw"])
        ranked = sorted(found, key=lambda n: len(found[n]), reverse=True)
        assert len(found[ranked[0]]) > len(found[ranked[1]])
        busiest[storey] = {"room": ranked[0], "pieces": len(found[ranked[0]]), "kw": sum(found[ranked[0]])}

    parts = {}
    for number, shape in shapes[1].items():
        areas = {name: exact(ring).intersection(shape).area for name, ring in compartments(1).items()}
        areas = {name: area for name, area in areas.items() if area > 0}
        assert all(area > 0.5 for area in areas.values())
        if len(areas) > 1:
            parts[number] = areas

    covered = shapely.union_all([exact(ring).buffer(1e-6) for _, ring in finishes(1)])
    uncovered = {number: shape.difference(covered).area for number, shape in shapes[1].items()}
    assert all(area < 0.001 or area > 0.3 for area in uncovered.values()), uncovered

    all_shafts = [exact(ring) for ring in shafts(1).values()]
    near = {}
    for name, at in columns(1).items():
        distance = min(shaft.distance(shapely.Point(at)) for shaft in all_shafts)
        assert not 0.9 < distance < 1.1, (name, distance)
        if distance < 1:
            near[name] = distance

    cut = exact(floor_slab()).difference(shapely.union_all(all_shafts))
    merged = {}
    for finish, ring in finishes(0):
        merged.setdefault(finish, []).append(exact(ring).buffer(1e-6))
    merged = {name: shapely.get_parts(shapely.union_all(shapes)) for name, shapes in merged.items()}

    return {
        "fire": fire,
        "codes": {number: normal_code(number) for storey in STOREYS for number in rooms(storey)},
        "rooms": {item["id"]: item["room"] or "outside" for item in items},
        "busiest": {"storeys": busiest, "outside": sum(item["room"] is None for item in items)},
        "nearest": {
            item["id"]: nearest_room(0, item["at"])[::-1]
            for item in items
            if item["storey"] == 0 and item["room"] is None
        },
        "compartments": parts,
        "uncovered": {number: area for number, area in uncovered.items() if area > 0.1},
        "clearance": near,
        "badcodes": sorted(item["id"] for item in items if item["bad"]),
        "nocodes": sorted(item["id"] for item in items if item["code"] is None),
        "shafts": {"area": cut.area, "corners": 6, "arcs": 2, "holes": 2},
        "merge": {name: sorted(shape.area for shape in shapes) for name, shapes in merged.items()},
        "locks": lock_groups()[1],
        "schedule": {
            number: {
                "storey": storey,
                "name": room["name"],
                "area": shapes[storey][number].area,
                "pieces": sum(item["room"] == number for item in items),
            }
            for storey in STOREYS
            for number, room in rooms(storey).items()
        },
        "comparison": code_list(items)[1],
        "neighbours": neighbours(shapes[2]),
    }


def neighbours(shapes):
    pairs = {}
    for (one, a), (other, b) in combinations(shapes.items(), 2):
        distance = a.distance(b)
        assert not 0.22 < distance < 0.28, (one, other, distance)
        if distance < 0.25:
            pairs[f"{one} {other}"] = distance
    return pairs


def code_list(items):
    """The rows of a list of equipment codes that was edited outside of Archicad, and what is different in it."""
    pick = random.Random(11)
    codes = {item["id"]: item["code"] for item in items}
    with_code = [name for name, code in codes.items() if code]
    without = [name for name, code in codes.items() if not code]
    changed = pick.sample(with_code, 12)
    new, emptied, removed = changed[:6], changed[6:8], changed[8:]
    listed = codes | {name: f"CHR-1/EG/{n:04d}" for n, name in enumerate(new)} | dict.fromkeys(emptied)
    listed |= {without[0]: "CHR-2/01/0100", "K-E901": "CHR-3/01/0901", "K-E902": "CHR-3/01/0902"}
    rows = [(name, code) for name, code in listed.items() if name not in removed]
    return rows, {
        "changed": sorted([*new, *emptied, without[0]]),
        "notInProject": ["K-E901", "K-E902"],
        "notInFile": sorted(removed),
    }


def normal_code(number):
    storey, rest = number[1:].split(".")
    digits, letter = rest.rstrip("ab"), rest[len(rest.rstrip("ab")) :]
    return f"K-{storey}-{int(digits):03d}" + (f"-{letter.upper()}" if letter else "")


def lock_groups():
    """The rows of a spreadsheet from a colleague who writes room numbers in their own way, and the right answers."""
    pick = random.Random(7)
    numbers = [number for storey in STOREYS for number in rooms(storey)]
    missing = {"K0.04", "K1.03b", "K2.12"}
    rows, answers_ = [], {}
    for number in numbers:
        if number in missing:
            answers_[number] = None
            continue
        storey, rest = number[1:].split(".")
        style = pick.choice(["K {0}-{1}", "k{0}.{1}", "K{0}/{1}", " K{0}.{1} "])
        group = f"LG-{pick.randint(1, 9)}"
        rows.append((style.format(storey, rest.upper() if pick.random() < 0.5 else rest), group))
        answers_[number] = group
    rows += [("K 3-01", "LG-2"), ("K0.44", "LG-5")]
    pick.shuffle(rows)
    return rows, answers_


def columns(storey):
    places = [(4 + 8 * i, y) for i in range(5) for y in (2.2, 6.4, 13.6, 17.0)]
    # Close to a shaft on storey 1, and two that only seem to be.
    places += [(7.2, 4.4), (21.3, 15.4), (39.8, 9.8), (7.3, 5.9), (22.0, 15.0)]
    return {f"K-C{storey}{n + 1:02d}": at for n, at in enumerate(places)}


# Archicad.


class Project:
    def __init__(self, port):
        core = ConnHeader(Port(port), initialize=False).core
        self.post, self.post_official = core.post_tapir_command, core.post_command
        self.made = []
        # Property values, written together at the end.
        self.values = []

    def create(self, command, key, items, values=()):
        elements = self.post(command, {key: items})["elements"]
        if failed := [element for element in elements if "elementId" not in element]:
            raise RuntimeError(f"{command}: {len(failed)} of {len(items)} failed, first {failed[0]}")
        ids = [{"elementId": element["elementId"]} for element in elements]
        self.made += ids
        for element, row in zip(ids, values, strict=False):
            self.values += [(element, name, value) for name, value in row.items() if value is not None]
        return ids

    def save(self, **more):
        text = json.dumps({"elements": self.made} | more, ensure_ascii=False, indent=1)
        (STATE / "building.json").write_text(text, encoding="utf-8")


def all_classifications(project):
    systems = project.post_official("API.GetAllClassificationSystems")["classificationSystems"]
    found = []

    def walk(items):
        for item in items:
            item = item["classificationItem"]
            found.append({"classificationItemId": item["classificationItemId"]})
            walk(item.get("children", []))

    for system in systems:
        ids = {"classificationSystemId": system["classificationSystemId"]}
        walk(project.post_official("API.GetAllClassificationsInSystem", ids)["classificationItems"])
    return found


def create_properties(project, group, names):
    """Text properties that every element can have. Returns the GUID of each."""
    project.post(
        "CreatePropertyGroups", {"propertyGroups": [{"propertyGroup": {"name": group, "description": "Agent test"}}]}
    )
    everywhere = all_classifications(project)
    definitions = [
        {
            "propertyDefinition": {
                "name": name,
                "description": "",
                "type": "string",
                "isEditable": True,
                "availability": everywhere,
                "group": {"name": group},
            }
        }
        for name in names
    ]
    made = project.post("CreatePropertyDefinitions", {"propertyDefinitions": definitions})["propertyIds"]
    if failed := [entry for entry in made if "propertyId" not in entry]:
        raise RuntimeError(f"Could not create properties: {failed[0]}")
    return {name: entry["propertyId"]["guid"] for name, entry in zip(names, made, strict=True)}


def write_values(project, properties, values):
    rows = [
        element | {"propertyId": {"guid": properties[name]}, "propertyValue": {"value": value}}
        for element, name, value in values
    ]
    results = project.post("SetPropertyValuesOfElements", {"elementPropertyValues": rows})["executionResults"]
    if failed := [result for result in results if not result["success"]]:
        raise RuntimeError(f"{len(failed)} of {len(rows)} property values were refused, first {failed[0]}")


def build(project):
    STATE.mkdir(parents=True, exist_ok=True)
    pick = random.Random(29)
    items = equipment(pick)
    wall_rows = []
    try:
        for storey in STOREYS:
            level = storey * STOREY_HEIGHT
            here = {"floorIndex": storey}
            project.create(
                "CreateZones",
                "zonesData",
                [
                    here
                    | {"id": f"K-Z-{number[1:]}", "name": room["name"], "numberStr": number, "height": 2.7}
                    | {
                        "allowOverlap": True,
                        "stampPosition": place(*exact(room["ring"]).representative_point().coords[0]),
                    }
                    | {"geometry": lists(room["ring"])}
                    for number, room in rooms(storey).items()
                ],
            )
            lines = []
            for line in walls(storey):
                text, minutes = pick.choice(FIRE)
                lines.append({"id": f"K-W{storey}{len(lines) + 1:02d}", "line": line, "text": text, "minutes": minutes})
            wall_rows += lines
            project.create(
                "CreateWalls",
                "wallsData",
                [
                    here
                    | {
                        "id": wall["id"],
                        "begCoordinate": place(*wall["line"][0]),
                        "endCoordinate": place(*wall["line"][1]),
                    }
                    | {"zCoordinate": level, "height": 2.7, "thickness": 0.2, "referenceLineLocation": "Center"}
                    for wall in lines
                ],
                [{"Fire spec": wall["text"]} for wall in lines],
            )
            project.create(
                "CreateColumns",
                "columnsData",
                [
                    here
                    | {"id": name, "coordinates": place(*at) | {"z": level}, "height": 2.7, "width": 0.3, "depth": 0.3}
                    for name, at in columns(storey).items()
                ],
            )
            slabs = [(f"K-S{storey}", None, floor_slab(), level)]
            slabs += [
                (f"K-FIN-{storey}-{n + 1:02d}", finish, ring, level + 0.02)
                for n, (finish, ring) in enumerate(finishes(storey))
            ]
            project.create(
                "CreateSlabs",
                "slabsData",
                [
                    here | {"id": name, "level": top, "referencePlaneLocation": "Top"} | lists(ring)
                    for name, _, ring, top in slabs
                ],
                [{"Finish": finish} for _, finish, *_ in slabs],
            )
            project.create(
                "CreateHatches",
                "hatchesData",
                [
                    {"id": name, "floorInd": storey} | lists(ring, "coordinates", "arcs")
                    for name, ring in (compartments(storey) | shafts(storey)).items()
                ],
            )
        part = library_part(project)
        project.create(
            "CreateObjects",
            "objectsData",
            [
                {"id": item["id"], "libraryPartName": part, "floorIndex": item["storey"]}
                | {"coordinates": place(*item["at"]) | {"z": item["storey"] * STOREY_HEIGHT}}
                | {"dimensions": {"x": 0.2, "y": 0.2, "z": 1}}
                for item in items
            ],
            [{"Equipment code": item["code"], "Power": item["power"]} for item in items],
        )
        properties = create_properties(project, GROUP, ["Fire spec", "Equipment code", "Power", "Finish"])
        write_values(project, properties, project.values)
        write_spreadsheet("lock groups", "Locks", [("Room", "Lock group"), *lock_groups()[0]])
        write_spreadsheet("equipment codes", "Codes", [("Element ID", "Code"), *code_list(items)[0]])
    finally:
        # Also after a failure, so that clean can remove what was made.
        project.save(answers=answers(wall_rows, items))
    print(f"Built {len(project.made)} elements with {len(project.values)} property values.")


def library_part(project):
    for name in LIBRARY_PARTS:
        result = project.post(
            "CreateObjects", {"objectsData": [{"libraryPartName": name, "coordinates": place(60, 0)}]}
        )
        if "elementId" in result["elements"][0]:
            project.post("DeleteElements", {"elements": [{"elementId": result["elements"][0]["elementId"]}]})
            return name
    raise RuntimeError(f"None of these library parts is loaded: {LIBRARY_PARTS}. Add the name of a small object.")


def write_spreadsheet(name, sheet, rows):
    import openpyxl

    book = openpyxl.Workbook()
    book.active.title = sheet
    for row in rows:
        book.active.append(row)
    book.save(STATE / f"{name}.xlsx")


def clean(project):
    state = json.loads((STATE / "building.json").read_text(encoding="utf-8"))
    delete(project, state["elements"])
    remove_properties(project, GROUP)


def delete(project, elements):
    if elements:
        results = project.post("DeleteElements", {"elements": elements})["executionResults"]
        print(f"Deleted {sum(result['success'] for result in results)} of {len(elements)} elements.")


def remove_properties(project, group):
    groups = project.post_official("API.GetAllPropertyGroupIds", {"propertyType": "UserDefined"})["propertyGroupIds"]
    details = project.post_official("API.GetPropertyGroups", {"propertyGroupIds": groups})
    for entry in details["propertyGroups"]:
        found = entry["propertyGroup"]
        if found["name"] == group:
            project.post("DeletePropertyGroups", {"propertyGroupIds": [{"propertyGroupId": found["propertyGroupId"]}]})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["build", "clean", "answers"])
    parser.add_argument("--port", type=int, default=19723)
    arguments = parser.parse_args()
    if arguments.action == "answers":
        state = json.loads((STATE / "building.json").read_text(encoding="utf-8"))
        sys.stdout.reconfigure(encoding="utf-8")
        print(json.dumps(state["answers"], ensure_ascii=False, indent=1))
    else:
        {"build": build, "clean": clean}[arguments.action](Project(arguments.port))
