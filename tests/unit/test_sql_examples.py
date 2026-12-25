"""Every example in docs/sql-examples.md runs as it is printed, and Archicad commands take what it returns."""

import re
from pathlib import Path

import pytest
from payloads import archicad_call_tool

from tapir_archicad_mcp.results.tables import Table
from tapir_archicad_mcp.tools.custom.result_tools import result_transform

SECTIONS = (Path(__file__).parents[2] / "docs/sql-examples.md").read_text(encoding="utf-8").split("\n### ")[1:]
EXAMPLES = {text.split("\n")[0]: text.split("```sql\n")[1].split("```")[0] for text in SECTIONS}


def guid(n):
    return f"00000000-0000-4000-8000-{n:012d}"


PROPERTY = {"propertyId": {"guid": guid(999)}}


def element(n):
    return {"elementId": {"guid": guid(n)}}


# Each table is a command, its parameters, and the answer of Tapir. The keys of a dict are the numbers of the elements.


def props(names, elements):
    answers = [
        {"propertyValues": [{"propertyValue": {"value": value}} if value is not None else error for value in values]}
        for values in elements.values()
        for error in [{"error": {"code": 1, "message": "No value"}}]
    ]
    params = {"elements": [*map(element, elements)], "properties": [PROPERTY] * len(names)}
    answer = {"propertyValuesForElements": answers}
    return "properties_get_property_values_of_elements", "GetPropertyValuesOfElements", params, answer, names


def details(elements):
    names = ("type", "id", "floorIndex", "details")
    answer = {"detailsOfElements": [dict(zip(names, values, strict=True)) for values in elements.values()]}
    return "elements_get_details_of_elements", "GetDetailsOfElements", {"elements": [*map(element, elements)]}, answer


def boxes(elements):
    names = ("xMin", "xMax", "yMin", "yMax", "zMin", "zMax")
    answer = {"boundingBoxes3D": [{"boundingBox3D": dict(zip(names, box, strict=True))} for box in elements.values()]}
    return "elements_get3_d_bounding_boxes", "Get3DBoundingBoxes", {"elements": [*map(element, elements)]}, answer


def hits(*pairs):
    params = {
        "elementsGroup1": [element(first) for first, _ in pairs],
        "elementsGroup2": [element(n) for _, n in pairs],
    }
    answer = [{"elementId1": element(a)["elementId"], "elementId2": element(b)["elementId"]} for a, b in pairs]
    return "elements_get_collisions", "GetCollisions", params, {"collisions": answer}


def points(*corners):
    return [{"x": x, "y": y} for x, y in corners]


def square(x):
    return {"polygonOutline": points((x, 0), (x + 4, 0), (x + 4, 4), (x, 4))}


def wall(start, end):
    return dict(zip(("begCoordinate", "endCoordinate"), points(start, end), strict=True))


# What the next command sends to Archicad.


def values(elements):
    return [{**element(n), **PROPERTY, "propertyValue": {"value": value}} for n, value in elements.items()]


WRITE = ("properties_set_property_values_of_elements", "SetPropertyValuesOfElements", {"elementPropertyValues": []})
CREATE = ("elements_create_slabs", "CreateSlabs", {"slabsData": []})
DELETE = ("elements_delete_elements", "DeleteElements", {"elements": []})
HIGHLIGHT = (
    "elements_highlight_elements",
    "HighlightElements",
    {"elements": [0, "elements"], "highlightedColors": [0, "colors"]},
)
RED, GREEN, ORANGE, GREY = [230, 25, 75, 255], [60, 180, 75, 255], [255, 140, 0, 255], [150, 160, 170, 255]

CASES = {
    "Copy between properties of the same element": (
        {"props": props(["source"], {1: ["A"], 2: [None], 3: ["C"]})},
        WRITE,
        [values({1: "A", 3: "C"})],
    ),
    "Copy between elements that share a value": (
        {
            "walls": props(["apartment", "fire"], {1: ["A1", "REI 30"], 2: ["A1", "REI 90"], 3: ["A2", None]}),
            "zones": props(["apartment", "fire"], {4: ["A1", "REI 90"], 5: ["A2", "REI 60"]}),
        },
        WRITE,
        [values({1: "REI 90", 3: "REI 60"})],
    ),
    "Set a value by a rule": (
        {"details": details({1: ("Column", "C", 0, {}), 2: ("Slab", "S", 1, {}), 3: ("Wall", "W", 0, {})})},
        WRITE,
        [values({1: "2027-03-01", 2: "2027-04-08"})],
    ),
    "List what failed": (
        {
            "written": (
                *WRITE[:2],
                {"elementPropertyValues": values({1: "A", 2: "B"})},
                {
                    "executionResults": [
                        {"success": True},
                        {"success": False, "error": {"code": 1, "message": "Locked"}},
                    ]
                },
            )
        },
        None,
        [{"row": 1, **element(2), "error": "Locked"}],
    ),
    "Number elements by position": (
        {
            "details": details({n: ("Column", "", 0, {}) for n in (1, 2, 3)}),
            "boxes": boxes({1: (5, 6, 0, 1, 0, 3), 2: (0, 1, 0.01, 1, 0, 3), 3: (0, 1, 4, 5, 0, 3)}),
        },
        WRITE,
        [values({2: "C0-01", 1: "C0-02", 3: "C0-03"})],
    ),
    "Read numbers out of messy text": (
        {"props": props(["fire"], {1: ["REI 60"], 2: ["ei-90"], 3: ["REI 90"]})},
        None,
        [{"minutes": 60, "walls": 1}, {"minutes": 90, "walls": 2}],
    ),
    "Total per week with a running total": (
        # A Monday and the Sunday after it, and the next Monday.
        {
            "props": props(
                ["day", "volume"], {1: ["2026-12-21", 1.5], 2: ["2026-12-27", 2], 3: ["2026-12-28", 4], 4: [None, 9]}
            )
        },
        None,
        [
            {"week": "2026-12-21", "elements": 2, "volume": 3.5, "total": 3.5},
            {"week": "2026-12-28", "elements": 1, "volume": 4, "total": 7.5},
        ],
    ),
    "Copy zone IDs to the elements they collide with": (
        {
            "details": details({n: ("Beam", "", 0, {}) for n in (1, 2, 3)}),
            "hits": hits((9, 1), (8, 1), (8, 2)),
            "zones": props(["id"], {8: ["A01"], 9: ["A02"]}),
        },
        WRITE,
        [values({1: "A01, A02", 2: "A01"})],
    ),
    "Find walls between two apartments": (
        {
            # The first wall is between the zones, the second at the outside, the third between them on the next floor.
            "walls": boxes({1: (4, 4.2, 0, 4, 0, 3), 2: (-0.2, 0, 0, 4, 0, 3), 3: (4, 4.2, 0, 4, 3, 6)}),
            "zones": boxes({8: (0, 4, 0, 4, 0, 3), 9: (4.2, 8, 0, 4, 0, 3)}),
        },
        WRITE,
        [values({1: "REI 90", 2: "REI 30", 3: "REI 30"})],
    ),
    "Find the room of each object": (
        {
            "objects": details(
                {
                    n: ("Object", "", floor, {"origin": {"x": x, "y": 1}})
                    for n, floor, x in ((1, 0, 5), (2, 0, 9), (3, 1, 5))
                }
            ),
            "zones": details(
                {
                    8: ("Zone", "", 0, {"numberStr": "01", **square(0)}),
                    9: ("Zone", "", 0, {"numberStr": "02", **square(4)}),
                }
            ),
        },
        None,
        [{**element(1), "room": "02"}, {**element(2), "room": None}, {**element(3), "room": None}],
    ),
    "Merge slabs": (
        {"slabs": details({n: ("Slab", "", 0, square(x)) for n, x in ((1, 0), (2, 4), (3, 20))})},
        CREATE,
        [
            [
                {"level": 0, "polygonCoordinates": points(*corners), "polygonArcs": [], "holes": []}
                for corners in (
                    [(0, 0), (0, 4), (8, 4), (8, 0), (0, 0)],
                    [(24, 4), (24, 0), (20, 0), (20, 4), (24, 4)],
                )
            ]
        ],
    ),
    "Find duplicate walls": (
        {
            "details": details(
                {
                    1: ("Wall", "", 0, wall((0, 0), (5, 0))),
                    2: ("Wall", "", 0, wall((5, 0), (0, 0))),
                    3: ("Wall", "", 1, wall((0, 0), (5, 0))),
                }
            )
        },
        DELETE,
        [[element(2)]],
    ),
    "Color elements by a property": (
        {"props": props(["apartment"], {1: ["A2"], 2: ["A1"], 3: [None], 4: ["A2"]})},
        HIGHLIGHT,
        [[element(2), element(1), element(4)], [RED, GREEN, GREEN]],
    ),
    "Show construction stages": (
        {"props": props(["day"], {1: ["2027-01-01"], 2: ["2027-01-08"], 3: [None]})},
        None,
        [
            {
                "stage": 1,
                "lastDay": "2027-01-01",
                "newElements": 1,
                "standing": 1,
                "elements": [element(1)],
                "colors": [ORANGE],
            },
            {
                "stage": 4,
                "lastDay": "2027-01-08",
                "newElements": 1,
                "standing": 2,
                "elements": [element(1), element(2)],
                "colors": [GREY, ORANGE],
            },
        ],
    ),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("heading", EXAMPLES)
async def test_an_example_does_what_the_document_says(heading, fake_archicad):
    tables, command, expected = CASES[heading]
    sources = {}
    for name, (tool, tapir, params, answer, *names) in tables.items():
        fake_archicad.on_tapir_command(tapir, answer)
        result = await archicad_call_tool(tool, {"port": 19723, "params": params}, "handle")
        source = {"$handle": result["resultHandle"]} | ({"entryNames": names[0]} if names else {})
        sources[name] = Table.model_validate(source)

    sql = re.sub("'<.+?>'", f"'{guid(999)}'", EXAMPLES[heading])
    result = (await result_transform(sources, sql)).structured_content
    if command is None:
        assert result["summary"]["preview"] == expected
        return
    tool, tapir, fields = command
    fake_archicad.on_tapir_command(tapir, {"executionResults": [{"success": True}] * len(expected[0])})
    params = {name: {"$handle": result["resultHandle"], "path": ["rows", *path]} for name, path in fields.items()}
    if command is HIGHLIGHT:
        params["nonHighlightedColor"] = [150, 150, 150, 255]
    await archicad_call_tool(tool, {"port": 19723, "params": params})
    sent = fake_archicad.calls[-1]
    assert sent[0] == tapir
    assert [sent[1][name] for name in fields] == expected
