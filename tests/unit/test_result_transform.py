import json
from itertools import count

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from payloads import archicad_call_tool, archicad_get_job

from tapir_archicad_mcp.app import mcp
from tapir_archicad_mcp.results.query import run_query
from tapir_archicad_mcp.results.records import cells, leaves
from tapir_archicad_mcp.results.sql_functions import SIGNATURES
from tapir_archicad_mcp.results.tables import Table, item_builder, table_rows
from tapir_archicad_mcp.tools.custom import result_tools

pytestmark = pytest.mark.asyncio

PORT = 19723
READ = "properties_get_property_values_of_elements"
WRITE = "properties_set_property_values_of_elements"
REFRESH = "elements_refresh_elements"


def guid(n):
    return f"00000000-0000-4000-8000-{n:012d}"


def element(n):
    return {"elementId": {"guid": guid(n)}}


def prop(n):
    return {"propertyId": {"guid": guid(900 + n)}}


def error(message):
    return {"error": {"code": 1, "message": message}}


def value(text):
    return {"propertyValue": {"value": text}}


def table(response, *path, names=None):
    return {"$handle": response["resultHandle"], "path": list(path)} | (
        {"entryNames": names} if names is not None else {}
    )


async def transform(sql, **tables):
    models = {name: Table.model_validate(source) for name, source in tables.items()}
    return (await result_tools.result_transform(models, sql)).structured_content


def table_cells(item):
    return cells(leaves(item))


def rows(sql, limits=None, **tables):
    return tuple(run_query(tables, sql, **(limits or {})).data["rows"])


async def read(fake_archicad, numbers, answers, properties=2):
    """A stored property read: a list of cells per element, or an error for the whole element."""
    items = [answer if isinstance(answer, dict) else {"propertyValues": answer} for answer in answers]
    fake_archicad.on_tapir_command("GetPropertyValuesOfElements", {"propertyValuesForElements": items})
    params = {"elements": [element(n) for n in numbers], "properties": [prop(n) for n in range(properties)]}
    return await archicad_call_tool(READ, {"port": PORT, "params": params}, "handle")


async def write(fake_archicad, source, results):
    fake_archicad.on_tapir_command("SetPropertyValuesOfElements", {"executionResults": results})
    params = {"elementPropertyValues": {"$handle": source["resultHandle"], "path": ["rows"]}}
    return await archicad_call_tool(WRITE, {"port": PORT, "params": params})


# Tables and items


@pytest.mark.parametrize(
    "item",
    [
        {"elementId": {"guid": "A"}, "size": {"x": 1, "y": 2.5}, "tags": ["é", {"n": 1}], "ok": True, "none": None},
        "plain text",
        7,
        [255, 0, 0, 255],
    ],
)
async def test_items_survive_flattening_and_rebuilding(item):
    record = cells(leaves(item))
    assert not any(isinstance(cell, (dict, list)) for cell in record.values())
    assert item_builder(list(record))(tuple(record.values())) == item


async def test_names_of_expressions_are_not_nested():
    assert rows("select max(t.a), 1.5, count(*) from t", t=[{"a": 1}]) == ({"max(t.a)": 1, "1.5": 1.5, "count(*)": 1},)


@pytest.mark.parametrize(
    ("sql", "message"),
    [
        ("select a, a from t", "two columns with the same name"),
        ("select a as `a[]`, a from t", "both with and without"),
        ("select 'x' as `a[]` from t", "must hold a list"),
        # As a null, this would be sent as if the field had been left out.
        ("select 'null' as `a[]` from t", "must hold a list"),
        ("select '{\"b\": 1}' as `a[]` from t", "must hold a list"),
        ("select 'null' as `value[]` from t", "must hold a list"),
        ("select 5 as `a[]` from t", "must hold a list"),
        ("select 5 as `a[]`, x'00' as b from t", "not text, a finite number or null"),
        ("select 9e999 as a from t", "not text, a finite number or null"),
        ("-- nothing", "one select statement"),
    ],
)
async def test_unusable_output_is_a_clear_error(sql, message):
    with pytest.raises(ToolError, match=message):
        rows(sql, t=[{"a": 1}])


async def test_a_property_read_has_one_row_per_element_and_a_named_column_per_property(fake_archicad):
    answers = [
        [value("60 min"), value("1.25")],
        [value("<Undefined>"), error("Not available")],
        error("Element not found"),
    ]
    source = await read(fake_archicad, [1, 2, 3], answers)
    result = await transform("select * from walls", walls=table(source, names=["fire", "area"]))
    columns = ["row", "result.row", "elementId.guid", "fire", "area", "error"]
    assert result["summary"]["tables"] == {"rows": {"rows": 3, "columns": columns}}
    assert result["summary"]["sources"] == {"walls": 3}
    assert result["summary"]["preview"] == [
        {"row": 0, **element(1), "fire": "60 min", "area": "1.25", "error": None},
        {"row": 1, **element(2), "fire": None, "area": None, "error": "fire: no value; area: Not available"},
        {"row": 2, **element(3), "fire": None, "area": None, "error": "Element not found"},
    ]


@pytest.mark.parametrize(
    ("columns", "message"),
    [
        (["fire"], r"propertyValues\[\] has 2 entries, but 1 are named"),
        (["fire", "FIRE"], "different from each other"),
        (["fire", "Row"], "different from each other and from 'row'"),
        (["fire", "elementId.guid"], "already used by the items"),
    ],
)
async def test_property_columns_must_match_the_read(fake_archicad, columns, message):
    source = await read(fake_archicad, [1], [[value("a"), value("b")]])
    with pytest.raises(ToolError, match=message):
        await transform("select * from walls", walls=table(source, names=columns))


async def test_without_columns_a_property_read_keeps_its_list(fake_archicad):
    source = await read(fake_archicad, [1], [[value("a"), value("<Undefined>")]])
    names = ["row", "elementId.guid", "propertyValues[]", "error"]
    assert source["summary"]["tables"] == {"propertyValuesForElements": {"rows": 1, "columns": names}}
    sql = "select p.key, p.value->'propertyValue'->>'value' as value"
    result = await transform(f"{sql} from t, json_each(t.`propertyValues[]`) p", t=table(source))
    assert [(row["key"], row["value"]) for row in result["summary"]["preview"]] == [(0, "a"), (1, None)]


async def test_columns_name_the_entries_of_any_list(fake_archicad):
    pair = [{"classificationId": {"system": "s1", "item": "i1"}}, error("Not classified")]
    answers = [{"classificationIds": pair}, error("Element not found")]
    fake_archicad.on_tapir_command("GetClassificationsOfElements", {"elementClassifications": answers})
    systems = [{"classificationSystemId": {"guid": guid(n)}} for n in (1, 2)]
    params = {"elements": [element(1), element(2)], "classificationSystemIds": systems}
    name = "classifications_get_classifications_of_elements"
    source = await archicad_call_tool(name, {"port": PORT, "params": params}, "handle")
    sql = "select `use.classificationId.item` as item, fire, error from t"
    result = await transform(sql, t=table(source, names=["use", "fire"]))
    assert result["summary"]["preview"] == [
        {"item": "i1", "fire": None, "error": "fire: Not classified"},
        {"item": None, "fire": None, "error": "Element not found"},
    ]


async def test_a_typed_read_has_its_values_in_the_same_columns(fake_archicad):
    def typed(status, **more):
        return {"propertyValue": {"type": "number", "status": status} | more}

    answers = [[typed("normal", value=1.5)], [typed("notAvailable")]]
    items = [{"propertyValues": cells_} for cells_ in answers]
    fake_archicad.on_tapir_command("GetTypedPropertyValuesOfElements", {"propertyValuesForElements": items})
    params = {"elements": [element(1), element(2)], "properties": [prop(1)]}
    name = "properties_get_typed_property_values_of_elements"
    source = await archicad_call_tool(name, {"port": PORT, "params": params}, "handle")
    sql = "select fire, `fire.propertyValue.status` as status from t"
    result = await transform(sql, t=table(source, names=["fire"]))
    assert result["summary"]["preview"] == [{"fire": 1.5, "status": "normal"}, {"fire": None, "status": "notAvailable"}]
    # Both columns also come through select *, although fire cannot be a value and hold the status as well.
    everything = await transform("select * from t", t=table(source, names=["fire"]))
    again = await transform(sql, t=table(everything))
    assert again["summary"]["preview"] == result["summary"]["preview"]


@pytest.mark.parametrize("kind", ["displayValue", "nonLocalizedValue"])
async def test_a_chosen_option_is_in_the_named_column(kind, fake_archicad):
    option = {"propertyValue": {"type": "singleEnum", "status": "normal", "value": {"type": kind, kind: "REI 60"}}}
    fake_archicad.on_tapir_command(
        "GetTypedPropertyValuesOfElements", {"propertyValuesForElements": [{"propertyValues": [option]}]}
    )
    source = await archicad_call_tool(
        "properties_get_typed_property_values_of_elements",
        {"port": PORT, "params": {"elements": [element(1)], "properties": [prop(1)]}},
        "handle",
    )
    result = await transform("select fire from t", t=table(source, names=["fire"]))
    assert result["summary"]["preview"] == [{"fire": "REI 60"}]


async def test_named_entries_have_the_same_columns_whatever_is_missing(fake_archicad):
    """An unclassified element has no item, which must not turn its system into the value."""
    system = {"classificationSystemId": {"guid": guid(5)}}
    classified = system | {"classificationItemId": {"guid": guid(6)}}
    name = "classifications_get_classifications_of_elements"
    sql = "select `use.classificationSystemId.guid` as system, `use.classificationItemId.guid` as item from t"
    for entries in ([system], [system, classified]):
        answers = [{"classificationIds": [entry]} for entry in entries]
        fake_archicad.on_tapir_command("GetClassificationsOfElements", {"elementClassifications": answers})
        params = {"elements": [element(n) for n in range(len(entries))], "classificationSystemIds": [system]}
        source = await archicad_call_tool(name, {"port": PORT, "params": params}, "handle")
        result = await transform(sql, t=table(source, names=["use"]))
        assert (
            result["summary"]["preview"]
            == [{"system": guid(5), "item": None}, {"system": guid(5), "item": guid(6)}][: len(entries)]
        )
        with pytest.raises(ToolError, match="no such column: use"):
            await transform("select use from t", t=table(source, names=["use"]))


async def test_no_entry_names_are_the_same_as_none(fake_archicad):
    source = await read(fake_archicad, [1], [[value("a")]], 1)
    result = await transform("select `propertyValues[]` as p from t", t=table(source, names=[]))
    assert result["summary"]["tables"]["rows"]["rows"] == 1


async def test_a_cut_preview_says_how_much_is_missing():
    assert "rowsNotInPreview" not in run_query({"t": [{"a": 1}] * 20}, "select a from t").summary
    assert run_query({"t": [{"a": 1}] * 28}, "select a from t").summary["rowsNotInPreview"] == 8


async def test_the_list_must_be_named_when_a_result_has_several(fake_archicad):
    fake_archicad.on_tapir_command("GetAddOnVersion", {"a": [1], "b": [2]})
    source = await archicad_call_tool("app_get_add_on_version", {"port": PORT}, "handle")
    with pytest.raises(ToolError, match=r"several lists.*\['a', 'b'\]"):
        await transform("select * from t", t=table(source))
    assert (await transform("select * from t", t=table(source, "b")))["summary"]["preview"][0]["value"] == 2
    with pytest.raises(ToolError, match=r"leave entryNames out.*Choose columns in the sql"):
        await transform("select * from t", t=table(source, "b", names=["x"]))


async def test_an_output_field_that_repeats_an_input_field_keeps_both(fake_archicad):
    fake_archicad.on_tapir_command("RefreshElements", {"executionResults": [{"success": True, **element(2)}]})
    source = await archicad_call_tool(REFRESH, {"port": PORT, "params": {"elements": [element(1)]}}, "handle")
    result = await transform("select `elementId.guid` as a, `result.elementId.guid` as b from t", t=table(source))
    assert result["summary"]["preview"] == [{"a": guid(1), "b": guid(2)}]


async def test_a_read_without_an_input_list_has_its_own_ids(fake_archicad):
    zone = {**element(1), "type": "Zone"}
    fake_archicad.on_tapir_command("GetDetailsOfElements", {"detailsOfElements": [zone]})
    params = {"filter": {"types": ["Zone"]}, "fields": ["elementId", "type"]}
    source = await archicad_call_tool("elements_get_details_of_elements", {"port": PORT, "params": params}, "handle")
    assert source["summary"]["tables"]["detailsOfElements"]["columns"] == ["row", "elementId.guid", "type", "error"]
    result = await transform("select `elementId.guid` from t", t=table(source))
    assert result["summary"]["preview"] == [element(1)]


async def test_a_column_means_the_same_in_every_row(fake_archicad):
    """The second attribute was not sent by GUID, but its new GUID must not take the place of a sent one."""
    copies = [{"attributeId": {"guid": guid(n)}} for n in (11, 12)]
    fake_archicad.on_tapir_command("DuplicateAttributes", {"attributeIds": copies})
    sent = [
        {"attributeId": {"guid": guid(1)}, "newName": "A"},
        {"attributeType": "Layer", "attributeIndex": 3, "newName": "B"},
    ]
    name = "attributes_duplicate_attributes"
    source = await archicad_call_tool(name, {"port": PORT, "params": {"attributes": sent}}, "handle")
    sql = "select `attributeId.guid` as sent, `result.attributeId.guid` as made from t"
    preview = (await transform(sql, t=table(source)))["summary"]["preview"]
    assert preview == [{"sent": guid(1), "made": guid(11)}, {"sent": None, "made": guid(12)}]


async def test_a_query_works_the_same_without_data(fake_archicad):
    """Otherwise a correct query fails only because nothing was found."""
    fake_archicad.on_tapir_command("GetElementsByCriteria", {"elements": []})
    params = {"port": PORT, "params": {"types": ["Wall"]}}
    found = await archicad_call_tool("elements_get_elements_by_criteria", params, "handle")
    assert found["summary"]["tables"]["elements"]["columns"] == ["row", "elementId.guid", "error"]
    none = await transform("select `elementId.guid`, row as nr from t", t=table(found))
    assert none["summary"]["tables"]["rows"] == {"rows": 0, "columns": ["row", "elementId.guid", "nr", "error"]}
    assert (await transform("select nr from t", t=table(none)))["summary"]["sources"] == {"t": 0}
    with pytest.raises(ToolError, match=r"no such column: oops.*t: row, elementId.guid, nr, error"):
        await transform("select oops from t", t=table(none))
    values = await read(fake_archicad, [], [])
    result = await transform("select fire from t", t=table(values, names=["fire", "area"]))
    assert result["summary"]["preview"] == []


async def test_an_optional_field_that_no_item_has_is_null(fake_archicad):
    source = await read(fake_archicad, [1], [[value("60 min")]], properties=1)
    result = await transform("select fire, `error` from t", t=table(source, names=["fire"]))
    assert result["summary"]["preview"] == [{"fire": "60 min", "error": None}]
    details = {"detailsOfElements": [{"type": "Wall"}]}
    fake_archicad.on_tapir_command("GetDetailsOfElements", details)
    params = {"port": PORT, "params": {"elements": [element(1)]}}
    source = await archicad_call_tool("elements_get_details_of_elements", params, "handle")
    result = await transform("select t.type, t.floorIndex from t", t=table(source))
    assert result["summary"]["preview"] == [{"type": "Wall", "floorIndex": None}]
    # A field that the query does not mention stays out of select *.
    result = await transform("select * from t", t=table(source))
    assert set(result["summary"]["preview"][0]) == {"row", "elementId", "type", "error"}


# From results to a write


async def test_a_lookup_copy_sends_complete_rows_and_reports_the_others(fake_archicad):
    walls = await read(fake_archicad, [1, 2, 3], [[value("A1")], [value("A9")], [value("A2")]], 1)
    zones = await read(fake_archicad, [11, 12], [[value("A2"), value("30")], [value("A1"), value("60")]])
    copied = await transform(
        f"""select w.`elementId.guid`, '{guid(905)}' as `propertyId.guid`, z.fire as `propertyValue.value`
        from walls w left join zones z on z.apartment = w.apartment order by w.row""",
        walls=table(walls, names=["apartment"]),
        zones=table(zones, names=["apartment", "fire"]),
    )
    assert copied["deliveryReason"] == "query"
    assert copied["summary"]["rowsWithNull"] == 1 and copied["summary"]["nulls"] == {"propertyValue.value": 1}

    written = await write(fake_archicad, copied, [{"success": True}, error("Locked")])
    assert fake_archicad.calls[-1][1]["elementPropertyValues"] == [
        {**element(1), **prop(5), **value("60")},
        {**element(3), **prop(5), **value("30")},
    ]
    assert written["summary"]["outcomes"] == {"success": 1, "failed": 1, "upstream_failed": 1}
    outcome = await transform("select `elementId.guid` as id, error from written", written=table(written))
    assert outcome["summary"]["preview"] == [
        {"id": guid(1), "error": None},
        {"id": guid(2), "error": "not sent"},
        {"id": guid(3), "error": "Locked"},
    ]


async def test_a_null_never_reaches_a_command(fake_archicad):
    """Without the null, the first call would remove a classification, and the second would not be a dry run."""
    source = await read(fake_archicad, [1], [[value("a")]], 1)
    system = f"'{guid(5)}' as `classificationId.classificationSystemId.guid`"
    row = await transform(
        f"select `elementId.guid`, {system}, null as `classificationId.classificationItemId`, null as dryRun from t",
        t=table(source),
    )
    calls = len(fake_archicad.calls)

    def selected(*path):
        return {"$handle": row["resultHandle"], "path": ["rows", 0, *path]}

    classify = "classifications_set_classifications_of_elements"
    with pytest.raises(ToolError, match="contains a null"):
        await archicad_call_tool(classify, {"port": PORT, "params": {"elementClassifications": [selected()]}})
    params = {"elementPropertyValues": [{**element(1), **prop(1), **value("x")}], "dryRun": selected("dryRun")}
    with pytest.raises(ToolError, match="contains a null"):
        await archicad_call_tool(WRITE, {"port": PORT, "params": params})
    assert len(fake_archicad.calls) == calls


async def test_a_null_inside_a_list_makes_a_row_incomplete():
    sql = "select json_group_array(json_object('guid', a)) as `ids[]`, 'null' as name from t group by a"
    result = run_query({"t": [{"a": None}, {"a": "x"}, {"a": "null"}]}, sql)
    assert (result.summary["rowsWithNull"], result.summary["nulls"]) == (1, {"ids[]": 1})
    assert [slot.is_success for slot in result.batches["rows"].outcomes.slots] == [False, True, True]


async def test_successfully_written_elements_can_be_passed_on(fake_archicad):
    fake_archicad.on_tapir_command("RefreshElements", {"executionResults": [{"success": True}, error("Locked")]})
    params = {"elements": [element(1), element(2)]}
    first = await archicad_call_tool(REFRESH, {"port": PORT, "params": params}, "handle")
    done = await transform("select `elementId.guid` from t where error is null", t=table(first))
    fake_archicad.on_tapir_command("RefreshElements", {"executionResults": [{"success": True}]})
    reference = {"$handle": done["resultHandle"], "path": ["rows"]}
    await archicad_call_tool(REFRESH, {"port": PORT, "params": {"elements": reference}})
    assert fake_archicad.calls[-1] == ("RefreshElements", {"elements": [element(1)]})


async def test_nothing_is_sent_when_no_row_is_complete(fake_archicad):
    source = await read(fake_archicad, [1], [[value("<Undefined>")]], 1)
    sql = f"select `elementId.guid`, '{guid(905)}' as `propertyId.guid`, x as `propertyValue.value` from t"
    prepared = await transform(sql, t=table(source, names=["x"]))
    calls = len(fake_archicad.calls)
    written = await write(fake_archicad, prepared, [])
    assert len(fake_archicad.calls) == calls
    assert written["summary"]["outcomes"] == {"success": 0, "failed": 0, "upstream_failed": 1}


async def test_a_query_result_is_a_table_for_the_next_query(fake_archicad):
    source = await read(fake_archicad, [1, 2], [[value("b")], [value("<Undefined>")]], 1)
    first = await transform("select row, x, error from t order by row desc", t=table(source, names=["x"]))
    second = await transform("select * from t", t=table(first))
    # row is the position in this table; the earlier query's own row column is kept next to it.
    assert second["summary"]["preview"] == [
        {"row": 0, "result": {"row": 1}, "x": None, "error": "x: no value"},
        {"row": 1, "result": {"row": 0}, "x": "b", "error": None},
    ]


async def test_every_select_star_gives_the_earlier_row_numbers_a_name_of_their_own():
    result = run_query({"t": [{"a": "x"}]}, "select * from t")
    for _ in range(2):
        records, _ = table_rows("t", Table.model_validate(table({"resultHandle": "result:local"}, "rows")), result)
        result = run_query({"t": records}, "select * from t")
    columns = result.summary["tables"]["rows"]["columns"]
    assert columns == ["row", "result.result.result.row", "result.result.row", "result.row", "a", "error"]
    # The listed names are the real ones.
    records, _ = table_rows("t", Table.model_validate(table({"resultHandle": "result:local"}, "rows")), result)
    listed = ", ".join(f"`{column}`" for column in columns)
    assert len(run_query({"t": records}, f"select {listed} from t").data["rows"]) == 1


@pytest.mark.parametrize("lists", [("'[1]'", "null"), ("null", "'[]'"), ("null", "null")])
async def test_a_missing_list_keeps_its_column(lists, fake_archicad):
    source = await read(fake_archicad, [1], [[value("a")]], 1)
    sql = " union all ".join(f"select {text} as `tags[]`, {text} as `a.b[]` from t" for text in lists)
    first = await transform(sql, t=table(source))
    second = await transform("select * from t", t=table(first))
    assert first["summary"]["tables"]["rows"]["columns"] == ["row", "tags[]", "a.b[]", "error"]
    assert second["summary"]["tables"]["rows"]["columns"] == ["row", "result.row", "tags[]", "a.b[]", "error"]
    expected = [None if text == "null" else json.loads(text.strip("'")) for text in lists]
    assert [(row["tags"], row["a"]["b"]) for row in second["summary"]["preview"]] == [(x, x) for x in expected]


async def test_a_skipped_row_without_its_list_keeps_the_column(fake_archicad):
    source = await read(fake_archicad, [1, 2], [[value("a")], [value("b")]], 1)
    outline = """'[{"x": 0, "y": 0}, {"x": 1, "y": 0}, {"x": 1, "y": 1}]'"""
    sql = f"select 0.5 as level, case row when 0 then {outline} end as `polygonCoordinates[]` from t"
    slabs = await transform(sql, t=table(source))
    fake_archicad.on_tapir_command("CreateSlabs", {"elements": [element(5)]})
    params = {"slabsData": {"$handle": slabs["resultHandle"], "path": ["rows"]}}
    created = await archicad_call_tool("elements_create_slabs", {"port": PORT, "params": params})
    preview = (await transform("select * from t", t=table(created)))["summary"]["preview"]
    assert [len(row["polygonCoordinates"] or ()) for row in preview] == [3, 0]
    assert [row["error"] for row in preview] == [None, "not sent"]


async def test_pairing_by_position_keeps_the_longer_list():
    paired = rows("select t.id, s.x from t left join s on s.row = t.row", t=[{"id": 1}, {"id": 2}], s=[{"x": "a"}])
    assert paired == ({"id": 1, "x": "a"}, {"id": 2, "x": None})


async def test_lists_become_json_for_json_each():
    records = [table_cells({"id": "a", "parts": [{"n": 1}, {"n": 2}]})]
    split = "select t.id, json_extract(p.value, '$.n') as n from t, json_each(t.`parts[]`) p"
    assert rows(split, t=records) == ({"id": "a", "n": 1}, {"id": "a", "n": 2})
    assert rows("select `parts[]` from t", t=records) == ({"parts": [{"n": 1}, {"n": 2}]},)


# The engine


async def test_extra_functions():
    records = [{"x": x} for x in ("2.5", "1e1", "SW-1", "1_000", "", None, 4, "inf")]
    assert [row["n"] for row in rows("select num(x) as n from t", t=records)] == [
        2.5,
        10,
        None,
        None,
        None,
        None,
        4,
        None,
    ]
    totals = rows(
        "select median(x) as m, round(stddev(x), 3) as s, stddev(1) as one from t where row < 1 or row in (1, 6)",
        t=records,
    )
    assert totals == ({"m": 4, "s": 3.969, "one": 0},)
    assert rows("select median('a') as m, stddev(5) as s", t=records) == ({"m": None, "s": None},)
    assert rows("select lower('ÉPÜLET') as l, upper('ház') as u, num(null) as n", t=[]) == (
        {"l": "épület", "u": "HÁZ", "n": None},
    )


async def test_guids_match_in_either_case():
    """Archicad's answers and the sent inputs can write the same GUID differently."""
    low, high = "f18fa98c-bfc2-4e15-8779-3d1e77606a31", "F18FA98C-BFC2-4E15-8779-3D1E77606A31"
    tables = {
        "a": [{"guid": None}, table_cells({"guid": high})],
        "b": [{"guid": low, "n": 1}],
        "c": [table_cells({"items": [{"guid": low}]})],
    }
    assert rows("select a.guid, b.n from a join b on b.guid = a.guid", **tables) == ({"guid": high, "n": 1},)
    for sql in (
        f"select count(*) as value from a where guid = '{low}'",
        "select count(*) as value from a where guid in (select guid from b)",
        "with x as (select guid from a) select count(*) as value from b join x on x.guid = b.guid",
        "select count(*) as value from c, json_each(c.`items[]`) i join a on json_extract(i.value, '$.guid') = a.guid",
        "select count(*) as value from (select guid from a where guid not null union select guid from b)",
    ):
        assert rows(sql, **tables) == (1,), sql


async def test_accented_letters_sort_next_to_their_base_letter():
    names = [{"n": n} for n in ("Zóna", "épület", "Ablak", "Eresz", "Épület")]
    ordered = rows("select n as value from t order by n collate nocase, row", t=names)
    assert ordered == ("Ablak", "épület", "Épület", "Eresz", "Zóna")
    assert rows("select count(*) as value from t where n = 'ÉPÜLET' collate nocase", t=names) == (2,)
    assert rows("select count(*) as value from t where n = 'EPULET' collate nocase", t=names) == (0,)
    # Quoted text stays as it is, and an apostrophe in a comment does not start one.
    assert rows("select 'it''s collate nocase' as value from t limit 1", t=names) == ("it's collate nocase",)
    for comment in ("-- don't\n", "/* don't */"):
        assert rows(f"select count(*) as value from t where {comment} n = 'ÉPÜLET' COLLATE  nocase", t=names) == (2,)


@pytest.mark.parametrize(
    "sql",
    [
        "attach 'other.db' as other",
        "vacuum into 'copy.db'",
        "delete from t",
        "update t set a = 2",
        "insert into t values (1, 2, 3)",
        "create table x (a)",
        "drop table t",
        "pragma table_info(t)",
        "select * from pragma_database_list",
        "select load_extension('x')",
    ],
)
async def test_only_reading_is_allowed(sql, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ToolError, match="Only reading is allowed|cannot VACUUM"):
        rows(sql, t=[{"a": 1}])
    assert not list(tmp_path.iterdir())


async def test_runaway_queries_are_stopped():
    records = [{"a": "x" * 1000}] * 100
    endless = "with recursive c(x) as (select 1 union all select x + 1 from c) select max(x) from c"
    with pytest.raises(ToolError, match="stopped after 0.2 seconds"):
        rows(endless, {"max_seconds": 0.2}, t=records)
    with pytest.raises(ToolError, match="Loading table 't' took longer than the 0.05 seconds"):
        rows("select 1", {"max_seconds": 0.05}, t=({"a": n} for n in count()))
    # The limit counts bytes, so the table itself fits and its product with itself does not.
    with pytest.raises(ToolError, match="results may take 1 MB"):
        rows("select a.a from t a, t b", {"max_bytes": 1_000_000}, t=records)
    with pytest.raises(ToolError, match="too big"):
        rows("select hex(zeroblob(9000000)) as big", t=records)
    with pytest.raises(ToolError, match="results may take 0 MB"):
        rows("select count(*) from t", {"max_bytes": 50_000}, t=records)
    assert len(rows("select a from t", {"max_bytes": 1_000_000}, t=records)) == 100


@pytest.mark.parametrize(
    ("sql", "parts"),
    [
        ("select aera from t", ["no such column: aera", "t: row, area, error"]),
        ('select "aera" from t', ["no such column", "t: row, area, error"]),
        ("select soundex(area) from t", ["no such function", "num(x), lower(x)", "st_union(shape)"]),
        ("select 1; select 2", ["one statement at a time"]),
        ("selec 1", ["syntax error"]),
    ],
)
async def test_sql_errors_say_what_is_available(sql, parts):
    with pytest.raises(ToolError) as caught:
        rows(sql, t=[{"area": 1}])
    assert all(part in str(caught.value) for part in parts)


async def test_the_preview_is_bounded_and_wide_tables_are_shortened():
    result = run_query({"t": [{"a": "x" * 1000}] * 30}, "select a from t")
    assert 0 < len(result.summary["preview"]) < 20 and result.summary["tables"]["rows"]["rows"] == 30
    assert run_query({"t": [{"a": "x" * 100_000}]}, "select a from t").summary["preview"] == []
    with pytest.raises(ToolError, match="c98, … 52 more"):
        rows("select nothing from t", t=[{f"c{n}": n for n in range(150)}])


async def test_the_preview_cuts_long_lists_and_the_stored_rows_do_not():
    result = run_query(
        {"t": [{"n": n} for n in range(12)]}, "select json_group_array(json_array(n, 0)) as `a.b[]` from t"
    )
    assert result.summary["preview"] == [{"a": {"b": [[0, 0], [1, 0], [2, 0], "… 9 more"]}}]
    assert len(result.data["rows"][0]["a"]["b"]) == 12


async def test_a_handle_response_lists_the_tables_it_offers(fake_archicad):
    pairs = [{"elementId1": {"guid": guid(1)}, "elementId2": {"guid": guid(2)}, "hasBodyCollision": True}]
    fake_archicad.on_tapir_command("GetCollisions", {"collisions": pairs})
    group = {"elementsGroup1": [element(1)], "elementsGroup2": [element(2)]}
    hits = await archicad_call_tool("elements_get_collisions", {"port": PORT, "params": group}, "handle")
    names = ["row", "elementId1.guid", "elementId2.guid", "hasBodyCollision", "error"]
    assert hits["summary"]["tables"] == {"collisions": {"rows": 1, "columns": names}}


# The tool


async def test_the_description_lists_every_extra_function():
    description = {tool.name: tool for tool in mcp._tool_manager.list_tools()}["result_transform"].description
    assert all(signature in description for signature in SIGNATURES)


async def test_a_client_call_with_plain_json(fake_archicad):
    source = await read(fake_archicad, [1], [[value("a")]], 1)
    arguments = {"tables": {"walls": table(source, names=["x"])}, "sql": "select x as value from walls"}
    result = await mcp.call_tool("result_transform", arguments)
    assert json.loads(result.content[0].text)["summary"]["preview"] == ["a"]
    for tables in ({"bad name": table(source, names=["x"])}, {}):
        with pytest.raises(ToolError):
            await mcp.call_tool("result_transform", {"tables": tables, "sql": "select 1"})


async def test_jobs_list_the_result_handle_of_an_inline_result(fake_archicad):
    fake_archicad.on_tapir_command("GetAddOnVersion", {"version": "3.1.0"})
    assert await archicad_call_tool("app_get_add_on_version", {"port": PORT}) == {"version": "3.1.0"}
    source = (await archicad_get_job())["jobs"][0]
    result = await transform("select version as value from t", t=table(source))
    assert result["summary"]["preview"] == ["3.1.0"]
    newest = (await archicad_get_job())["jobs"][0]
    assert (newest["command"], newest["port"]) == ("result_transform", None)
    assert newest["resultHandle"] == result["resultHandle"]


async def test_an_unknown_handle_fails_before_a_job_starts(job_store):
    with pytest.raises(ToolError, match="Unknown or expired resultHandle"):
        await transform("select 1", t={"$handle": "result:gone"})
    assert not job_store.list_jobs()["jobs"]
