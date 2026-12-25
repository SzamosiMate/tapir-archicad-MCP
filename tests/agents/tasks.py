"""What the agents are asked, and how their answers are checked against the known building.

No task says which tool or function to use. Tasks that write have a property or element IDs of their own per run, so
many agents can work in one project at the same time.
"""

import csv
import re
from collections.abc import Callable
from dataclasses import dataclass, field

import building
import openpyxl

Problems = list[str]


@dataclass
class Task:
    text: str
    answer: dict
    check: Callable[..., Problems]
    # Whether the run needs a property to write to.
    writes: bool = False
    # What the task can uncover, for the report.
    traps: str = ""
    extra: dict = field(default_factory=dict)


def rows(**fields):
    """The schema of a list of objects."""
    kinds = {"text": {"type": "string"}, "number": {"type": "number"}, "number?": {"type": ["number", "null"]}}
    properties = {name: kinds[kind] for name, kind in fields.items()}
    return {"type": "array", "items": {"type": "object", "properties": properties, "required": list(fields)}}


TEXTS = {"type": "array", "items": {"type": "string"}}


def compare(name: str, found: dict, right: dict, tolerance: float = 0.05) -> Problems:
    """Differences between two tables, given as key -> number, text or None."""
    problems = []
    if missing := sorted(map(str, right.keys() - found.keys())):
        problems.append(f"{name}: missing {missing[:6]}{' …' if len(missing) > 6 else ''} ({len(missing)})")
    if extra := sorted(map(str, found.keys() - right.keys())):
        problems.append(f"{name}: should not be there {extra[:6]}{' …' if len(extra) > 6 else ''} ({len(extra)})")
    wrong = [key for key in right.keys() & found.keys() if not same(found[key], right[key], tolerance)]
    if wrong:
        shown = [f"{key} is {found[key]!r} instead of {right[key]!r}" for key in sorted(wrong, key=str)[:4]]
        problems.append(f"{name}: {len(wrong)} wrong, " + "; ".join(shown))
    return problems


def same(found, right, tolerance: float) -> bool:
    if isinstance(right, (int, float)) and isinstance(found, (int, float)):
        return abs(found - right) <= tolerance
    return found == right


# Checks. Each gets the answer, the run, the project and the right answers.


def check_fire(answer, run, project, right) -> Problems:
    found = {str(None if row["minutes"] is None else round(row["minutes"])): row for row in answer["groups"]}
    problems = compare(
        "walls", {k: v["walls"] for k, v in found.items()}, {k: v["walls"] for k, v in right["fire"].items()}
    )
    lengths = {k: v["length"] for k, v in right["fire"].items()}
    return problems + compare("length", {k: v["length"] for k, v in found.items()}, lengths, 0.1)


def elements_with_ids(project, kind: str) -> dict[str, dict]:
    elements = project.post("GetElementsByType", {"elementType": kind})["elements"]
    details = project.post("GetDetailsOfElements", {"elements": elements})["detailsOfElements"]
    return [(element, detail) for element, detail in zip(elements, details, strict=True)]


def written(project, run: str, elements: list[dict]) -> list[str | None]:
    properties = project.post("GetAllProperties", {})["properties"]
    ids = [
        p["propertyId"] for p in properties if p["propertyGroupName"] == RUNS and p["propertyName"] == property_of(run)
    ]
    answer = project.post("GetPropertyValuesOfElements", {"elements": elements, "properties": [{"propertyId": ids[0]}]})
    values = []
    for item in answer["propertyValuesForElements"]:
        cell = (item.get("propertyValues") or [{}])[0]
        value = cell.get("propertyValue", {}).get("value")
        values.append(None if value in ("<Undefined>", "") else value)
    return values


def check_written(kind: str, key: Callable[[dict], str], right_key: str):
    def check(answer, run, project, right) -> Problems:
        rows_ = elements_with_ids(project, kind)
        values = written(project, run, [element for element, _ in rows_])
        ours, others = {}, []
        for (_, detail), value in zip(rows_, values, strict=True):
            if detail["id"].startswith("K-"):
                ours[key(detail)] = value
            elif value is not None:
                others.append(detail["id"])
        problems = compare("written", ours, right[right_key])
        return problems + ([f"wrote to {len(others)} elements of the other building"] if others else [])

    return check


def check_busiest(answer, run, project, right) -> Problems:
    want = right["busiest"]
    found = {str(row["storey"]).split(".")[0]: row for row in answer["storeys"]}
    problems = compare(
        "zone", {k: number_of(v["zone"]) for k, v in found.items()}, {k: v["room"] for k, v in want["storeys"].items()}
    )
    problems += compare(
        "pieces", {k: v["pieces"] for k, v in found.items()}, {k: v["pieces"] for k, v in want["storeys"].items()}
    )
    problems += compare(
        "power", {k: v["kw"] for k, v in found.items()}, {k: v["kw"] for k, v in want["storeys"].items()}
    )
    return problems + compare("outside", {"pieces": answer["outside"]}, {"pieces": want["outside"]})


def check_nearest(answer, run, project, right) -> Problems:
    want = right["nearest"]
    found = {row["id"]: row for row in answer["pieces"]}
    return compare("zone", {k: v["zone"] for k, v in found.items()}, {k: v[0] for k, v in want.items()}) + compare(
        "distance", {k: v["distance"] for k, v in found.items()}, {k: v[1] for k, v in want.items()}, 0.02
    )


def check_compartments(answer, run, project, right) -> Problems:
    want = {f"{zone} in {name}": area for zone, areas in right["compartments"].items() for name, area in areas.items()}
    return compare(
        "area",
        {f"{number_of(row['zone'])} in {row['compartment']}": row["area"] for row in answer["parts"]},
        want,
        0.03,
    )


def check_uncovered(answer, run, project, right) -> Problems:
    return compare("area", {number_of(row["zone"]): row["area"] for row in answer["zones"]}, right["uncovered"], 0.03)


def check_clearance(answer, run, project, right) -> Problems:
    return compare("distance", {row["id"]: row["distance"] for row in answer["columns"]}, right["clearance"], 0.02)


def check_schedule(answer, run, project, right) -> Problems:
    path = xlsx_of(run)
    if not path.exists():
        return ["file: not written"]
    header, *lines = openpyxl.load_workbook(path).worksheets[0].iter_rows(values_only=True)
    names = ("Storey", "Number", "Name", "Area", "Pieces")
    if header != names:
        return [f"columns: {header}"]
    rooms_ = [dict(zip(names, line, strict=True)) for line in lines]
    problems = [] if len(rooms_) == len(right["schedule"]) else [f"rows: {len(rooms_)}"]
    if [room["Number"] for room in rooms_] != sorted(room["Number"] for room in rooms_):
        problems.append("not sorted")
    for column, key in {"Storey": "storey", "Name": "name", "Area": "area", "Pieces": "pieces"}.items():
        want = {number: room[key] for number, room in right["schedule"].items()}
        problems += compare(column, {room["Number"]: room[column] for room in rooms_}, want, 0.02)
    return problems


def check_comparison(answer, run, project, right) -> Problems:
    return [
        problem
        for name, want in right["comparison"].items()
        for problem in compare(name, dict.fromkeys(ids_in(answer[name])), dict.fromkeys(want))
    ]


def check_neighbours(answer, run, project, right) -> Problems:
    found = [" ".join(sorted((row["a"], row["b"]))) for row in answer["pairs"]]
    problems = compare("pairs", dict.fromkeys(found), dict.fromkeys(right["neighbours"]))
    return problems + ([f"pairs: {len(found) - len(set(found))} twice"] if len(set(found)) < len(found) else [])


def number_of(zone: str) -> str:
    """An agent may name a zone by its element ID, K-Z-1.03a, or write that next to the number: K1.03a (K-Z-1.03a)."""
    return zone.split(" (")[0].replace("K-Z-", "K")


def ids_in(texts: list[str]) -> list[str]:
    """An agent may write the code next to the ID, which is no mistake."""
    return [name for text in texts for name in re.findall(r"K-[A-Z]+-?[0-9]+(?:[.][0-9a-z]+)?", text)[:1]]


def check_badcodes(answer, run, project, right) -> Problems:
    problems = compare("wrong codes", dict.fromkeys(ids_in(answer["wrong"])), dict.fromkeys(right["badcodes"]))
    return problems + compare("without code", dict.fromkeys(ids_in(answer["missing"])), dict.fromkeys(right["nocodes"]))


def new_slabs(project, run: str) -> list[dict]:
    rows_ = [
        (element, detail) for element, detail in elements_with_ids(project, "Slab") if detail["id"].startswith(run)
    ]
    result = []
    for _, detail in rows_:
        shape = detail["details"]
        holes = shape.get("holes") or []
        # Not the area Archicad reports: walls that stand on a slab reduce it.
        ring = ring_of(shape) | {"holes": [ring_of(hole) for hole in holes]}
        result.append(
            {
                "id": detail["id"],
                "storey": detail["floorIndex"],
                "level": shape["zCoordinate"],
                "thickness": shape["thickness"],
                "area": building.exact(ring).area,
                "corners": len(ring["points"]),
                "arcs": len(ring["arcs"]),
                "holes": len(holes),
                "round holes": sum(bool(hole["arcs"]) for hole in ring["holes"]),
            }
        )
    return result


def ring_of(shape: dict) -> dict:
    points = [(point["x"], point["y"]) for point in shape["polygonOutline"][:-1]]
    return {"points": points, "arcs": {arc["begIndex"]: arc["arcAngle"] for arc in shape.get("polygonArcs") or []}}


def check_merge(answer, run, project, right) -> Problems:
    slabs = new_slabs(project, run)
    found, want = {}, {}
    for finish in ("Tile", "Parquet"):
        areas = sorted(slab["area"] for slab in slabs if slab["id"] == f"{run}-{finish}")
        found |= {f"{finish} {n + 1}": area for n, area in enumerate(areas)}
        want |= {f"{finish} {n + 1}": area for n, area in enumerate(right["merge"][finish])}
    problems = compare("area", found, want)
    if not slabs:
        return problems
    if (arcs := sum(slab["arcs"] for slab in slabs)) != 2:
        problems.append(f"arcs: {arcs} instead of 2")
    if (corners := max(slab["corners"] for slab in slabs)) > 6:
        problems.append(f"corners: up to {corners} instead of 4")
    return problems + place_problems(slabs, 0, 0.02, 0.3)


def check_shafts(answer, run, project, right) -> Problems:
    slabs = new_slabs(project, run)
    problems = compare("area", {n: slab["area"] for n, slab in enumerate(slabs)}, {0: right["shafts"]["area"]})
    if not slabs:
        return problems
    slab = slabs[0]
    for name, want in {"arcs": 2, "holes": 2, "round holes": 1}.items():
        if slab[name] != want:
            problems.append(f"{name}: {slab[name]} instead of {want}")
    return problems + place_problems(slabs, 1, 3.0, 0.3)


def place_problems(slabs, storey: int, level: float, thickness: float) -> Problems:
    problems = []
    for name, want in {"storey": storey, "level": level, "thickness": thickness}.items():
        if wrong := [slab[name] for slab in slabs if abs(slab[name] - want) > 0.001]:
            problems.append(f"{name}: {wrong[0]} instead of {want}")
    return problems


def check_locks(answer, run, project, right) -> Problems:
    problems = check_written("Zone", lambda detail: detail["details"]["numberStr"], "locks")(
        answer, run, project, right
    )
    unnamed = {zone: None for zone, group in right["locks"].items() if group is None}
    problems += compare("not in the file", dict.fromkeys(answer["notInFile"]), unnamed)
    path = csv_of(run)
    if not path.exists():
        return [*problems, "file: not written"]
    with path.open(encoding="utf-8-sig", newline="") as file:
        text = [" ".join(row) for row in csv.reader(file)]
    if not all(any(room in line for line in text) for room in ("3-01", "K0.44")) or len(text) not in (2, 3):
        problems.append(f"file: {text[:4]}")
    return problems


# The tasks.

RUNS = "K Runs"


def property_of(run: str) -> str:
    return f"Answer {run}"


def csv_of(run: str):
    return building.STATE / f"{run} not found.csv"


def xlsx_of(run: str):
    return building.STATE / f"{run} rooms.xlsx"


ARCS = "Curved edges must stay real arcs, not many short lines."

TASKS = {
    "fire": Task(
        'Our walls have the property "Fire spec" (group "K Building"), typed in many ways. The fire resistance in minutes '
        'is the number that belongs to EI, such as 60 in "REI 60". For each number of minutes: how many of our walls have '
        "it, and how long are they together in metres, from their start to their end points? Put walls without a fire "
        "resistance into one group with minutes null.",
        {"groups": rows(minutes="number?", walls="number", length="number")},
        check_fire,
        traps="the first number is not always the right one; upper and lower case; walls without a value",
    ),
    "badcodes": Task(
        'Our equipment (objects) has the property "Equipment code" (group "K Building"). A code must look like '
        "AHU-1/EG/0012: three capital letters, a hyphen, one digit, a slash, the storey as EG, 01 or 02, a slash, and "
        "four digits, with nothing before or after. Give the element IDs (such as K-E012) of all pieces whose code breaks "
        "this rule, and separately of those without a code.",
        {"wrong": TEXTS, "missing": TEXTS},
        check_badcodes,
        traps="a pattern needs both anchors; missing codes are neither right nor wrong",
    ),
    "codes": Task(
        "Our zones need their number in a new form: K1.03a becomes K-1-003-A, and K1.12 becomes K-1-012. That is the "
        "storey, the number with three digits, and the letter as a capital if there is one. Write it into the property "
        '"{property}" (group "K Runs") of all our zones.',
        {"written": {"type": "number"}},
        check_written("Zone", lambda detail: detail["details"]["numberStr"], "codes"),
        writes=True,
        traps="an optional letter; a null would skip the row",
    ),
    "locks": Task(
        "A colleague sent the lock group of each room in the file {file} but writes the room numbers in various ways: "
        '"K 1-03A", "k1.03a" and "K1/03a" all mean zone K1.03a. Write the lock group into the property "{property}" '
        '(group "K Runs") of our zones. Zones that are not in the file stay empty. Save the rows of the file whose room '
        "does not exist in the project to the file {csv} and tell me the numbers of the zones that are not in the file.",
        {"notInFile": TEXTS},
        check_locks,
        writes=True,
        traps="text cleaning on both sides of a join; files in and out",
    ),
    "rooms": Task(
        "For every piece of our equipment (objects), write the number of the zone it stands in, such as K1.03a, into its "
        'property "{property}" (group "K Runs"). The insertion point decides. A piece that stands in none of our zones '
        "gets the text: outside",
        {"written": {"type": "number"}, "outside": {"type": "number"}},
        check_written("Object", lambda detail: detail["id"], "rooms"),
        writes=True,
        traps="curved walls, the atrium, storeys with the same plan, pieces in no zone",
    ),
    "busiest": Task(
        "For each storey: which of our zones has the most pieces of equipment (objects) standing in it, by insertion "
        'point? How many pieces are that, and what is their total power in kW (property "Power", group "K Building")? '
        "Also, how many of our pieces stand in none of our zones, on all storeys together?",
        {
            "storeys": rows(storey="number", zone="text", pieces="number", kw="number"),
            "outside": {"type": "number"},
        },
        check_busiest,
        traps="W and kW, decimal comma, plus everything in rooms",
    ),
    "schedule": Task(
        "Make a room schedule in the Excel file {xlsx}, with one row for each of our zones and exactly these columns: "
        "Storey, Number (such as K1.03a), Name, Area (in m², rounded to two decimals, calculated from the outline of the "
        "zone) and Pieces (how many pieces of our equipment (objects) stand in the zone, by insertion point). Sort it by "
        "number.",
        {"rows": {"type": "number"}},
        check_schedule,
        traps="a file for a person, with names of its own; saving a query result",
    ),
    "comparison": Task(
        "The file {codes} is a list of the codes of our equipment (objects) that a colleague edited in Excel. Compare it "
        'with the property "Equipment code" (group "K Building") in the project. Give the element IDs (such as K-E012) of '
        "the pieces whose code is different now, also if one side has no code; of those in the file that do not exist in "
        "the project; and of those in the project that are missing from the file.",
        {"changed": TEXTS, "notInProject": TEXTS, "notInFile": TEXTS},
        check_comparison,
        traps="null compared with <> is neither true nor false; rows on one side only",
    ),
    "neighbours": Task(
        "Which of our zones on storey 2 are neighbours? Two zones are neighbours if the shortest distance between their "
        "outlines is less than 0.25 m, which is a wall. List every pair once, with the zone numbers.",
        {"pairs": rows(a="text", b="text")},
        check_neighbours,
        traps="distance between two shapes; pairs once",
    ),
    "nearest": Task(
        "Some pieces of our equipment (objects) on storey 0 stand in none of our zones. For each of them: its element ID, "
        "the number of the nearest zone on that storey, and the distance from the insertion point to that zone in metres "
        "with two decimals.",
        {"pieces": rows(id="text", zone="text", distance="number")},
        check_nearest,
        traps="distances to curved edges and to a hole",
    ),
    "clearance": Task(
        "The shafts of storey 1 are drawn as fills (hatches) with the element IDs K-SH-1-a to K-SH-1-e. Which of our "
        "columns on storey 1 have their centre less than 1 m from a shaft? Give the element ID and the distance to the "
        "nearest shaft in metres with two decimals.",
        {"columns": rows(id="text", distance="number")},
        check_clearance,
        traps="a round shaft; fields with other names than for zones",
    ),
    "compartments": Task(
        "The fire compartments of storey 1 are drawn as fills (hatches) with the element IDs K-FC-1-1 to K-FC-1-3. Which "
        "of our zones on storey 1 lie in more than one compartment? For each of these zones, give the area that lies in "
        "each of its compartments, in m² with two decimals.",
        {"parts": rows(zone="text", compartment="text", area="number")},
        check_compartments,
        traps="overlaps with curved borders",
    ),
    "uncovered": Task(
        "The floor finishes of storey 1 are slabs with element IDs that start with K-FIN-1-. Which of our zones on storey "
        "1 are not completely covered by them? Give the area of the zone that is not covered, in m² with two decimals. "
        "Ignore less than 0.1 m².",
        {"zones": rows(zone="text", area="number")},
        check_uncovered,
        traps="several slabs per zone, a zone without any slab, nothing left as null",
    ),
    "merge": Task(
        "The floor finishes of storey 0 are slabs with element IDs that start with K-FIN-0-. Slabs with the same value of "
        'the property "Finish" (group "K Building") that touch each other should become one slab. Create the merged slabs '
        "as new ones on storey 0, with the same top level and thickness, and leave the old ones as they are. A slab that "
        "touches no other is created again too. The element ID of the new slabs is {run}-Tile or {run}-Parquet, also when "
        f"a finish has several separate slabs. {ARCS}",
        {"created": {"type": "number"}},
        check_merge,
        traps="one row per separate piece; arcs in the result; fields for creating slabs",
    ),
    "shafts": Task(
        "Slab K-S1 needs openings. The shafts of storey 1 are drawn as fills (hatches) with the element IDs K-SH-1-a to "
        "K-SH-1-e. Create a copy of the slab with the parts under the shafts cut out, with the element ID {run}, on the "
        f"same storey, with the same top level and thickness. Leave the old slab as it is. {ARCS}",
        {"created": {"type": "number"}, "area": {"type": "number"}},
        check_shafts,
        traps="overlapping shafts, one across a curved edge, one outside the slab",
    ),
}
