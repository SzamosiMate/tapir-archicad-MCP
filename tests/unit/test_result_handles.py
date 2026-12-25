import asyncio
from dataclasses import replace
from threading import Event
from uuid import UUID

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from multiconn_archicad.utilities.results.batch_results import BatchResult, BatchSlot
from payloads import archicad_call_tool, archicad_get_job
from pydantic import BaseModel, ValidationError

from tapir_archicad_mcp.jobs import JobSettings
from tapir_archicad_mcp.results.budget import ResultBudget
from tapir_archicad_mcp.results.contracts import CommandMetadata, Positional, Presentation
from tapir_archicad_mcp.results.delivery import Completion, ResultMode, delivery_reason
from tapir_archicad_mcp.results.model import Batch, StoredResult
from tapir_archicad_mcp.results.query import run_query
from tapir_archicad_mcp.results.references import select
from tapir_archicad_mcp.results.tables import Table
from tapir_archicad_mcp.tools.custom.functions import archicad_get_command_schema
from tapir_archicad_mcp.tools.custom.result_tools import result_read, result_transform
from tapir_archicad_mcp.tools.tool_registry import (
    TOOL_CALLABLE_REGISTRY,
    get_command,
    register_tool_for_dispatch,
)

pytestmark = pytest.mark.asyncio

DETAILS = "elements_get_details_of_elements"
REFRESH = "elements_refresh_elements"


def item(n, kind="element"):
    return {kind + "Id": {"guid": str(UUID(int=n))}}


def slabs(count):
    corners = [{"x": 0, "y": 0}, {"x": 1, "y": 0}, {"x": 1, "y": 1}]
    return [{"level": float(n), "polygonCoordinates": corners} for n in range(count)]


def failure(n=1):
    return {"error": {"code": n, "message": "Unavailable item"}}


def parameters(**kwargs):
    return {"port": 19723, "params": kwargs}


async def values(response, *path):
    """Tapir's own items at a stored path, with gaps where a position was never sent."""
    read = await result_read(response["resultHandle"], list(path), maxEntries=100)
    return [entry["value"] for entry in read.structured_content["entries"]]


def reference(response, *path):
    return {"$handle": response["resultHandle"], "path": list(path)}


@pytest.fixture
def incomplete_rows(job_store):
    """A reference to a retained list of elements, of which the first ones are missing."""

    def store(count, missing):
        slots = [BatchSlot.upstream_failed()] * missing + [
            BatchSlot.success(item(n)) for n in range(1, count + 1 - missing)
        ]
        items = [slot.value if slot.is_success else {} for slot in slots]
        result = StoredResult({"rows": items}, {}, {"rows": Batch(BatchResult(tuple(slots)))})
        job = job_store.submit("fixture_source", 19723, {}, lambda _: Completion(result, "requested", {}))
        job.future.result(timeout=2)
        return {"$handle": job.result_handle, "path": ["rows"]}

    return store


async def test_chained_batches_forward_successes_and_keep_positions(fake_archicad):
    elements = [item(i) for i in range(1, 110)] + [item(1)]
    fake_archicad.on_tapir_command("CreateSlabs", {"elements": elements[:100] + [failure()] * 10})
    source = await archicad_call_tool("elements_create_slabs", parameters(slabsData=slabs(110)))
    fake_archicad.on_tapir_command(
        "RefreshElements",
        {"executionResults": [{"success": True}] * 85 + [failure(7)] * 15},
    )
    result = await archicad_call_tool(REFRESH, parameters(elements=reference(source, "elements")))
    assert result["deliveryReason"] == "references"
    assert result["summary"]["outcomes"] == {"success": 85, "failed": 15, "upstream_failed": 10}
    assert result["summary"]["errorGroups"][0]["count"] == 15
    assert fake_archicad.calls[-1] == ("RefreshElements", {"elements": elements[:100]})
    outcomes = await values(result, "executionResults")
    assert outcomes[84:86] == [{"success": True}, failure(7)]
    assert await values(result, "executionResults", 109) == [{"skipped": "upstream_failed"}]
    assert len(fake_archicad.calls) == 2


async def test_unsent_positions_keep_the_input_their_source_knows(job_store, fake_archicad):
    fake_archicad.on_tapir_command("RefreshElements", {"executionResults": [{"success": True}]})
    rows = [item(1), item(2)]
    slots = BatchResult((BatchSlot.success(rows[0]), BatchSlot.upstream_failed()))
    for inputs, expected in ((tuple(rows), rows), (None, [item(1), None])):
        completion = Completion(StoredResult({"rows": rows}, {}, {"rows": Batch(slots, inputs)}), "requested", {})
        job = job_store.submit("fixture_source", 19723, {}, lambda _, completion=completion: completion)
        job.future.result(timeout=2)
        source = {"resultHandle": job.result_handle}
        written = await archicad_call_tool(REFRESH, parameters(elements=reference(source, "rows")))
        stored = job_store.get_result(written["resultHandle"]).result.batches["executionResults"]
        assert list(stored.inputs) == expected
        assert fake_archicad.calls[-1] == ("RefreshElements", {"elements": [item(1)]})


@pytest.fixture
def rows(incomplete_rows):
    """A reference to the one row that a list of select expressions gives."""

    async def query(expressions):
        table = Table.model_validate(incomplete_rows(1, missing=0))
        return reference(
            (await result_transform({"t": table}, f"select {expressions} from t")).structured_content, "rows"
        )

    return query


GUIDS = [str(UUID(int=n)) for n in range(1, 4)]


async def test_columns_a_read_does_not_take_are_left_out_and_reported(rows, fake_archicad):
    fake_archicad.on_tapir_command("GetDetailsOfElements", {"detailsOfElements": [failure()]})
    elements = await rows(f"'{GUIDS[0]}' as `elementId.guid`, 'W1' as `elementId.name`, 'K1.03' as zone")
    result = await archicad_call_tool(DETAILS, parameters(elements=elements))
    assert result["summary"]["ignoredColumns"] == {"elements": ["elementId.name", "zone"]}
    assert fake_archicad.calls[-1][1]["elements"] == [{"elementId": {"guid": GUIDS[0]}}]


@pytest.mark.parametrize(
    ("command", "argument", "fields"),
    [
        # Without the misspelled classificationItemId, this would remove the classification.
        (
            "classifications_set_classifications_of_elements",
            "elementClassifications",
            (
                f"'{GUIDS[1]}' as `classificationId.classificationSystemId.guid`, "
                f"'{GUIDS[2]}' as `classificationId.classificationItemID.guid`"
            ),
        ),
        # dryRun belongs next to the list. Without it, this would really write.
        (
            "properties_set_property_values_of_elements",
            "elementPropertyValues",
            f"'{GUIDS[1]}' as `propertyId.guid`, 'REI 90' as `propertyValue.value`, true as dryRun",
        ),
        # In a select *, only the row that failed has no null.
        ("elements_delete_elements", "elements", "'Not available' as error"),
    ],
)
async def test_a_command_that_writes_needs_exact_columns(command, argument, fields, rows, fake_archicad):
    items = await rows(f"'{GUIDS[0]}' as `elementId.guid`, {fields}")
    with pytest.raises(ToolError, match="extra_forbidden"):
        await archicad_call_tool(command, parameters(**{argument: items}))
    assert not fake_archicad.calls


async def test_a_retained_result_is_not_changed_by_leaving_out_columns(fake_archicad):
    fake_archicad.on_tapir_command("GetDetailsOfElements", {"detailsOfElements": [{**item(1), "id": "Wall"}]})
    details = await archicad_call_tool(DETAILS, parameters(elements=[item(1)]), "handle")
    result = await archicad_call_tool(DETAILS, parameters(elements=reference(details, "detailsOfElements")))
    assert result["summary"]["ignoredColumns"] == {"elements": ["id"]}
    assert fake_archicad.calls[-1][1]["elements"] == [item(1)]
    assert (await values(details, "detailsOfElements"))[0]["id"] == "Wall"


@pytest.mark.parametrize(
    "fields",
    [
        # Without a field that the command needs, the extra ones are likely to be its misspelled name.
        "1 as elementID, 'W1' as id",
        "1 as `elementId.id`, 'W1' as id",
    ],
)
async def test_columns_are_not_left_out_if_the_item_is_still_wrong(fields, rows, fake_archicad):
    with pytest.raises(ToolError, match=r"(?s)Resolved result references.*extra_forbidden.*params.elements.0.id"):
        await archicad_call_tool(DETAILS, parameters(elements=await rows(fields)))
    assert not fake_archicad.calls


async def test_an_item_is_never_emptied(rows, fake_archicad):
    # Every field of these keys is optional, so an empty key would pass.
    keys = await rows("1 as referenceID")
    with pytest.raises(ToolError, match="extra_forbidden"):
        await archicad_call_tool("mep_get_mep_preference_table_rows", parameters(tableId={"guid": GUIDS[0]}, keys=keys))
    assert not fake_archicad.calls


async def test_a_field_that_one_form_of_an_item_takes_is_not_extra(rows, fake_archicad):
    # A library part is given either by libraryPartName or by elementId, and each form refuses the other's field.
    fake_archicad.on_tapir_command("GetLibraryPartScripts", {"libraryPartScripts": [failure()]})
    parts = await rows("'Chair' as libraryPartName, 'K1.03' as zone")
    result = await archicad_call_tool("library_get_library_part_scripts", parameters(libraryParts=parts))
    assert result["summary"]["ignoredColumns"] == {"libraryParts": ["zone"]}
    assert fake_archicad.calls[-1][1]["libraryParts"] == [{"libraryPartName": "Chair"}]


async def test_an_item_that_fits_two_forms_is_refused(rows, fake_archicad):
    targets = await rows(f"'{GUIDS[0]}' as `elementId.guid`, 'Wall' as elementType")
    with pytest.raises(ToolError, match="extra_forbidden"):
        await archicad_call_tool("classifications_get_classification_item_visibility", parameters(targets=targets))
    assert not fake_archicad.calls


async def test_fields_written_in_the_call_itself_are_never_left_out(rows, fake_archicad):
    with pytest.raises(ToolError, match="extra_forbidden"):
        await archicad_call_tool(DETAILS, parameters(elements=[{**item(1), "id": "Wall"}]))
    row = await rows(f"'{GUIDS[0]}' as `elementId.guid`, 'W1' as id")
    with pytest.raises(ToolError, match="extra_forbidden"):
        await archicad_call_tool(DETAILS, parameters(elements=row, forced=True))
    assert not fake_archicad.calls


async def test_references_insert_the_values_of_items_unchanged(fake_archicad):
    """An acknowledgement is not turned into the identifier a command expects."""
    fake_archicad.on_tapir_command("RefreshElements", {"executionResults": [{"success": True}]})
    refreshed = await archicad_call_tool(REFRESH, parameters(elements=[item(1)]))
    with pytest.raises(ToolError, match="Resolved result references"):
        await archicad_call_tool(REFRESH, parameters(elements=reference(refreshed, "executionResults")))
    assert len(fake_archicad.calls) == 1


async def test_nested_refs_and_literal_values_validate_before_dispatch(fake_archicad):
    fake_archicad.on_tapir_command("GetAddOnVersion", {"version": "result:literal"})
    assert (await archicad_call_tool("app_get_add_on_version", {"port": 19723})) == {"version": "result:literal"}
    origin = await archicad_call_tool("app_get_add_on_version", {"port": 19723}, "handle")
    fake_archicad.on_tapir_command("SetElementInfoStrings", {"executionResults": [{"success": True}]})
    await archicad_call_tool(
        "elements_set_element_info_strings",
        parameters(elements=[{**item(1), "infoString": reference(origin, "version")}]),
    )
    assert fake_archicad.calls[-1][1]["elements"][0]["infoString"] == "result:literal"
    before = len(fake_archicad.calls)
    for ref in (
        reference(origin, "version", 0),
        reference(origin, "missing"),
        {"$handle": "result:expired"},
        {"$handle": "job:wrong"},
    ):
        with pytest.raises(ToolError):
            await archicad_call_tool(DETAILS, parameters(elements=ref))
    assert len(fake_archicad.calls) == before


def _store_slots(store, slots):
    batch = Batch(BatchResult(tuple(slots)))
    items = [slot.value if slot.is_success else failure() for slot in slots]
    result = StoredResult({"elements": items}, {"kind": "positional"}, {"elements": batch})
    job = store.submit("fixture_source", 19723, {}, lambda _: Completion(result, "requested", {}))
    job.future.result(timeout=2)
    return {"resultHandle": job.result_handle}


async def test_forwarded_batch_keeps_positions_and_never_dispatches_all_skipped(job_store, fake_archicad):
    class Params(BaseModel):
        elements: list[dict]

    command = "test_forwarded_alignment"
    observed = []

    def execute(conn_header, params):
        observed.append(params)
        return {"outcomes": [{"seen": element} for element in params.elements]}

    register_tool_for_dispatch(
        execute,
        command,
        command,
        "Tests forwarded alignment",
        params_model=Params,
        metadata=CommandMetadata(Presentation.SIZE_BASED, positional=Positional("elements", "outcomes", ())),
    )
    origin = _store_slots(
        job_store, [BatchSlot.failure("lost"), BatchSlot.success(item(1)), BatchSlot.upstream_failed()]
    )
    output = await archicad_call_tool(command, parameters(elements=reference(origin, "elements")))
    assert observed[0].elements == [item(1)]
    assert await values(output, "outcomes") == [
        {"skipped": "upstream_failed"},
        {"seen": item(1)},
        {"skipped": "upstream_failed"},
    ]
    skipped = _store_slots(job_store, [BatchSlot.upstream_failed(), BatchSlot.failure("lost")])
    output = await archicad_call_tool(command, parameters(elements=reference(skipped, "elements")))
    assert await values(output, "outcomes") == [{"skipped": "upstream_failed"}] * 2
    with pytest.raises(ToolError, match="never sent"):
        await archicad_call_tool(command, parameters(elements=[reference(output, "outcomes", 0)]))
    assert len(observed) == 1
    assert not fake_archicad.calls


def new_classifications(store, rows_with_description):
    """Rows for new classification items A, B and C. One without a description is not sent."""
    names = " union all ".join(f"select '{name}' as name" for name in "ABC")
    listed = ", ".join(f"'{name}'" for name in rows_with_description)
    sql = (
        f"select '{UUID(int=9)}' as `classificationSystemId.guid`, name as `classificationItemDetails.id`, "
        f"name as `classificationItemDetails.name`, case when name in ({listed}) then 'new' end as "
        f"`classificationItemDetails.description` from ({names})"
    )
    job = store.submit("rows", None, {}, lambda _: Completion(run_query({"t": []}, sql), "query", {}))
    job.future.result(timeout=2)
    return {"$handle": job.result_handle, "path": ["rows"]}


async def test_created_ids_keep_the_position_of_their_inputs(job_store, fake_archicad):
    create = "classifications_create_classification_items"
    rows = new_classifications(job_store, "AC")
    created = item(3, "classificationItem")
    # C exists, although one of its children failed.
    answer = {"executionResults": [failure(), failure()], "classificationItemIds": [failure(), created]}
    fake_archicad.on_tapir_command("CreateClassificationItems", answer)
    result = await archicad_call_tool(create, parameters(newClassificationItems=rows))
    assert len(fake_archicad.calls[-1][1]["newClassificationItems"]) == 2
    assert await values(result, "classificationItemIds") == [failure(), {"skipped": "upstream_failed"}, created]
    tables = {"t": Table.model_validate(reference(result, "classificationItemIds"))}
    sql = "select `classificationItemDetails.name` as name, `classificationItemId.guid` as id, error from t"
    joined = (await result_transform(tables, sql)).structured_content["summary"]["preview"]
    assert joined == [
        {"name": "A", "id": None, "error": "Unavailable item"},
        {"name": "B", "id": None, "error": "not sent"},
        {"name": "C", "id": str(UUID(int=3)), "error": None},
    ]

    # Each list is checked on its own.
    fake_archicad.on_tapir_command("CreateClassificationItems", {**answer, "classificationItemIds": [created]})
    result = await archicad_call_tool(create, parameters(newClassificationItems=rows))
    assert (
        result["summary"]["warning"] == "Archicad returned 1 classificationItemIds for 2 items; they may not line up."
    )
    assert [len(await values(result, name)) for name in answer] == [3, 1]

    # Without any item to send, both lists only have gaps.
    calls = len(fake_archicad.calls)
    result = await archicad_call_tool(create, parameters(newClassificationItems=new_classifications(job_store, "")))
    assert [await values(result, name) for name in answer] == [[{"skipped": "upstream_failed"}] * 3] * 2
    assert len(fake_archicad.calls) == calls


async def test_a_list_that_needs_an_item_can_be_skipped_as_a_whole(incomplete_rows, fake_archicad):
    """Nothing is sent, so it does not matter that the command does not take an empty list."""
    registered = [c for c in TOOL_CALLABLE_REGISTRY.values() if c.metadata.positional]
    tried = 0
    for command in registered:
        contract = command.metadata.positional
        try:
            command.params_model.model_validate({contract.input_field: []})
        except ValidationError as exc:
            if [problem["type"] for problem in exc.errors()] != ["too_short"]:
                continue
            tried += 1
            skipped = parameters(**{contract.input_field: incomplete_rows(2, missing=2)})
            result = await archicad_call_tool(command.name, skipped)
            assert await values(result, contract.output_field) == [{"skipped": "upstream_failed"}] * 2
    assert tried > 20
    assert not fake_archicad.calls


@pytest.mark.parametrize(
    "others, message",
    [({}, "projectFilePath"), ({"projectFilePath": 5}, "projectFilePath"), ({"projectFilePath": "C:/a.pln"}, None)],
)
async def test_a_skipped_list_does_not_hide_other_problems(others, message, incomplete_rows, fake_archicad):
    skipped = parameters(attributeTypes=incomplete_rows(2, missing=2), **others)
    if message is None:
        result = await archicad_call_tool("attributes_get_attributes_from_project", skipped)
        assert result["summary"]["outcomes"]["upstream_failed"] == 2
    else:
        with pytest.raises(ToolError, match=message):
            await archicad_call_tool("attributes_get_attributes_from_project", skipped)
    assert not fake_archicad.calls


async def test_a_list_without_any_row_is_still_too_short(incomplete_rows, fake_archicad):
    for empty in ([], incomplete_rows(0, missing=0)):
        with pytest.raises(ToolError, match="at least 1 item"):
            await archicad_call_tool("attributes_get_fonts_by_name", parameters(fontNames=empty))
    assert not fake_archicad.calls


async def test_an_empty_input_list_is_answered_by_tapir(fake_archicad):
    """Some commands return more than their list, so an empty one is not answered here."""
    fake_archicad.on_tapir_command("GetDetailsOfElements", {"detailsOfElements": []})
    assert await archicad_call_tool(DETAILS, parameters(elements=[])) == {"detailsOfElements": []}
    assert fake_archicad.calls == [("GetDetailsOfElements", {"elements": []})]


async def test_a_wrong_number_of_results_keeps_the_answer_but_not_the_inputs(job_store, fake_archicad):
    """The command has already run by then, so its answer must not be lost."""
    origin = _store_slots(
        job_store, [BatchSlot.success(item(1)), BatchSlot.failure("lost"), BatchSlot.success(item(2))]
    )
    fake_archicad.on_tapir_command("RefreshElements", {"executionResults": [{"success": True}]})
    result = await archicad_call_tool(REFRESH, parameters(elements=reference(origin, "elements")))
    assert result["summary"]["warning"] == "Archicad returned 1 executionResults for 2 items; they may not line up."
    assert result["summary"]["outcomes"] == {"success": 1, "failed": 0, "upstream_failed": 0}
    assert await values(result, "executionResults") == [{"success": True}]
    assert job_store.get_result(result["resultHandle"]).result.batches["executionResults"].inputs is None


async def test_a_wrong_number_of_results_is_never_answered_directly(fake_archicad):
    """A direct answer has no place for the warning."""
    fake_archicad.on_tapir_command("GetDetailsOfElements", {"detailsOfElements": [{"type": "Wall"}]})
    result = await archicad_call_tool(DETAILS, parameters(elements=[item(1), item(2)]), "inline")
    assert result["deliveryReason"] == "warning" and "may not line up" in result["summary"]["warning"]


async def test_an_empty_answer_to_a_write_failed(fake_archicad):
    """Tapir answers the second of two writes to the same property with an empty item."""
    fake_archicad.on_tapir_command("RefreshElements", {"executionResults": [{"success": True}, {}]})
    request = parameters(elements=[item(1), item(1)])
    direct = await archicad_call_tool(REFRESH, request, "inline")
    assert direct["executionResults"][0] == {"success": True}
    assert "no answer" in direct["executionResults"][1]["error"]["message"]
    result = await archicad_call_tool(REFRESH, request, "handle")
    assert result["summary"]["outcomes"] == {"success": 1, "failed": 1, "upstream_failed": 0}


async def test_an_empty_answer_to_a_read_is_an_answer(fake_archicad):
    fake_archicad.on_tapir_command("GetSubelementsOfHierarchicalElements", {"subelements": [{}]})
    name = "elements_get_subelements_of_hierarchical_elements"
    result = await archicad_call_tool(name, parameters(elements=[item(1)]), "handle")
    assert result["summary"]["outcomes"] == {"success": 1, "failed": 0, "upstream_failed": 0}


async def test_an_item_with_only_an_error_failed_and_one_with_data_is_kept(fake_archicad):
    """No metadata says what an error looks like, so an error the schema does not mention cannot lose the answer."""
    made = {"elements": [item(9)], "error": {"code": 5, "message": "One copy is missing"}}
    fake_archicad.on_tapir_command(
        "CopyElements", {"copies": [{"elements": [item(8)]}, {"elements": [], **failure()}, made]}
    )
    vector = {"x": 1.0, "y": 0.0, "z": 0.0}
    request = parameters(elements=[item(n) for n in (1, 2, 3)], offset=vector)
    result = await archicad_call_tool("elements_copy_elements", request, "handle")
    assert result["summary"]["outcomes"] == {"success": 2, "failed": 1, "upstream_failed": 0}
    groups = [(group["state"], group["message"]) for group in result["summary"]["errorGroups"]]
    assert groups == [("failed", "Unavailable item"), ("partial", "One copy is missing")]
    query = "select row, `elements[]`, error from copies"
    rows = await result_transform({"copies": Table(**{"$handle": result["resultHandle"]})}, query)
    assert rows.structured_content["summary"]["preview"] == [
        {"row": 0, "elements": [item(8)], "error": None},
        {"row": 1, "elements": [], "error": "Unavailable item"},
        {"row": 2, "elements": [item(9)], "error": "One copy is missing"},
    ]


async def test_flags_next_to_an_error_stay_readable(fake_archicad):
    invalid = {"isValid": False, **failure()}
    fake_archicad.on_tapir_command("CheckPropertyValues", {"results": [{"isValid": True}, invalid]})
    value = {"propertyId": {"guid": str(UUID(int=1))}, "propertyValue": {"value": "x"}}
    request = parameters(propertyValues=[value, value])
    result = await archicad_call_tool("properties_check_property_values", request, "handle")
    assert result["summary"]["outcomes"]["failed"] == 1
    table = Table(**{"$handle": result["resultHandle"]})
    rows = await result_transform({"checks": table}, "select row from checks where isValid = 0")
    assert rows.structured_content["summary"]["preview"] == [{"row": 1}]


async def test_a_whole_error_can_stand_in_for_the_result_list(fake_archicad):
    fake_archicad.on_tapir_command("ImportAttributesFromProject", failure())
    name = next(
        name for name, e in TOOL_CALLABLE_REGISTRY.items() if e.identity == ("tapir", "ImportAttributesFromProject")
    )
    arguments = parameters(projectFilePath="missing.pln", attributeTypes=["Layer"])
    assert await archicad_call_tool(name, arguments) == failure()


async def test_concurrent_calls_keep_source_positions_and_payloads_isolated(job_store, fake_archicad):
    left = _store_slots(job_store, [BatchSlot.success(item(1)), BatchSlot.failure("Left gap")])
    right = _store_slots(
        job_store, [BatchSlot.upstream_failed(), BatchSlot.failure("Right gap"), BatchSlot.success(item(2))]
    )
    observed = []

    def dispatch(command, parameters):
        observed.append((command, parameters))
        return {"executionResults": [{"success": True}]}

    fake_archicad.core.post_tapir_command = dispatch
    first, second = await asyncio.gather(
        archicad_call_tool(REFRESH, parameters(elements=reference(left, "elements")), "inline"),
        archicad_call_tool(REFRESH, parameters(elements=reference(right, "elements")), "inline"),
    )
    # Explicit inline still yields a handle: a result with references can hold gaps.
    assert first["deliveryReason"] == second["deliveryReason"] == "references"
    assert await values(first, "executionResults") == [{"success": True}, {"skipped": "upstream_failed"}]
    assert await values(second, "executionResults") == [
        {"skipped": "upstream_failed"},
        {"skipped": "upstream_failed"},
        {"success": True},
    ]
    assert sorted(args["elements"][0]["elementId"]["guid"] for _, args in observed) == [
        item(1)["elementId"]["guid"],
        item(2)["elementId"]["guid"],
    ]
    assert all(set(args) == {"elements"} for _, args in observed)


async def test_creation_keeps_its_inputs_and_forwards_only_created_ids(job_store, fake_archicad):
    fake_archicad.on_tapir_command("CreateSlabs", {"elements": [item(1), failure(9), item(2)]})
    source = await archicad_call_tool("elements_create_slabs", parameters(slabsData=slabs(3)))
    batch = job_store.get_result(source["resultHandle"]).result.batches["elements"]
    assert [slab["level"] for slab in batch.inputs] == [0, 1, 2]
    assert source["summary"]["errorGroups"][0]["code"] == 9
    assert source["summary"]["outcomes"]["failed"] == 1
    data = (await result_read(source["resultHandle"], ["elements", 1])).structured_content
    assert data["entries"][0]["value"] == failure(9)
    fake_archicad.on_tapir_command("GetDetailsOfElements", {"detailsOfElements": [item(1), item(2)]})
    fresh = await archicad_call_tool(DETAILS, parameters(elements=reference(source, "elements")))
    assert (await values(fresh, "detailsOfElements"))[1] == {"skipped": "upstream_failed"}
    assert fake_archicad.calls[-1][1]["elements"] == [item(1), item(2)]


async def test_admitted_reference_finishes_after_source_eviction(job_store, fake_archicad):
    fake_archicad.on_tapir_command("GetSelectedElements", {"elements": [item(1)]})
    source = await archicad_call_tool("elements_get_selected_elements", {"port": 19723})
    job_store.settings = JobSettings(async_threshold_seconds=0.01, max_completed_jobs=1)
    entered, release = Event(), Event()
    dispatch = fake_archicad.core.post_tapir_command

    def blocked(command, parameters):
        if command == "GetDetailsOfElements":
            entered.set()
            assert release.wait(5)
            return {"detailsOfElements": parameters["elements"]}
        return dispatch(command, parameters)

    fake_archicad.core.post_tapir_command = blocked
    pending = await archicad_call_tool(DETAILS, parameters(elements=reference(source, "elements")), "handle")
    try:
        assert await asyncio.to_thread(entered.wait, 2)
        # Another command would wait for this one, but a query does not need Archicad.
        await asyncio.to_thread(job_store.submit("query", None, {}, lambda _: {}).future.result, 5)
        with pytest.raises(ToolError, match="expired"):
            await result_read(source["resultHandle"])
    finally:
        release.set()
    async with asyncio.timeout(5):
        while (finished := await archicad_get_job(pending["jobHandle"]))["status"] == "running":
            pass
    assert finished["summary"]["outcomes"]["success"] == 1
    assert (await archicad_get_job(pending["jobHandle"])) == finished
    with pytest.raises(ToolError, match="jobHandle"):
        await archicad_get_job(finished["resultHandle"])
    with pytest.raises(ToolError, match="resultHandle"):
        await result_read(pending["jobHandle"])


async def test_bounded_large_text_and_path_specific_continuation(job_store, fake_archicad):
    job_store.settings = replace(job_store.settings, result_budget=ResultBudget(1600, 1600))
    text = "ő🙂<|endoftext|>" * 100
    fake_archicad.on_tapir_command("GetAddOnVersion", {"version": text, "other": 2})
    result = await archicad_call_tool("app_get_add_on_version", {"port": 19723}, "inline")
    assert result["deliveryReason"] == "byte_limit"
    current = None
    chunks = []
    other = None
    while True:
        page = await result_read(result["resultHandle"], maxEntries=5, continuation=current)
        encoded = page.content[0].text
        assert len(encoded.encode("utf-8")) <= 1600
        for entry in page.structured_content["entries"]:
            if entry["path"] == ["version"]:
                assert entry["textOffset"] == sum(map(len, chunks))
                chunks.append(entry["value"])
            else:
                other = entry["value"]
        if not page.structured_content["truncated"]:
            break
        current = page.structured_content["continuation"]
        with pytest.raises(ToolError, match="Invalid continuation"):
            await result_read(result["resultHandle"], ["version"], continuation=current)
    assert "".join(chunks) == text and other == 2
    assert len(fake_archicad.calls) == 1


async def test_delivery_boundaries_and_reviewed_preference():
    metadata = CommandMetadata(Presentation.SIZE_BASED)
    root = {"value": "<|endoftext|> Éléments"}
    raw = '{"value":"<|endoftext|> Éléments"}'
    size = len(raw.encode("utf-8"))
    assert delivery_reason(root, metadata, ResultMode.AUTO, ResultBudget(size, size)) is None
    assert delivery_reason(root, metadata, ResultMode.AUTO, ResultBudget(size - 1, size)) == "byte_limit"
    assert delivery_reason(root, metadata, ResultMode.INLINE, ResultBudget(size - 1, size)) is None
    assert delivery_reason(root, metadata, ResultMode.INLINE, ResultBudget(size - 1, size - 1)) == "byte_limit"
    prefer = CommandMetadata(Presentation.HANDLE_PREFERRED, inline_if_true="dryRun")
    assert delivery_reason(root, prefer, ResultMode.AUTO, ResultBudget()) is None
    root["elements"] = [item(1)]
    assert delivery_reason(root, prefer, ResultMode.AUTO, ResultBudget()) == "command_preference"
    assert delivery_reason(root, prefer, ResultMode.INLINE, ResultBudget()) is None
    assert delivery_reason({**root, "dryRun": True}, prefer, ResultMode.AUTO, ResultBudget()) is None


async def test_count_only_variant_stays_inline_but_identifier_results_use_handle(fake_archicad):
    command = "elements_get_elements_by_criteria"
    fake_archicad.on_tapir_command("GetElementsByCriteria", {"count": 3, "elements": []})
    assert await archicad_call_tool(command, parameters(countOnly=True)) == {"count": 3, "elements": []}
    fake_archicad.on_tapir_command("GetElementsByCriteria", {"count": 1, "elements": [item(1)]})
    result = await archicad_call_tool(command, parameters())
    assert result["summary"]["tables"]["elements"]["rows"] == 1 and result["notices"] == {"count": 1}


async def test_everything_outside_the_tables_is_shown_next_to_the_handle(fake_archicad):
    answer = {
        "attributes": [],
        "names": ["A" * 900, "B"],
        "error": {"code": 1, "message": "Partly read"},
        "big": "x" * 900,
    }
    fake_archicad.on_tapir_command("GetAttributesByType", answer)
    result = await archicad_call_tool("attributes_get_attributes_by_type", parameters(attributeType="Layer"), "handle")
    assert result["notices"] == {
        "names": {"count": 2, "truncated": True, "sample": "A" * 160},
        "error": answer["error"],
        "big": {"sample": "x" * 160, "truncated": True},
    }


async def test_rows_left_out_of_a_list_without_aligned_results_are_counted(incomplete_rows, fake_archicad):
    fake_archicad.on_tapir_command(
        "ChangeSelectionOfElements",
        {"executionResultsOfAddToSelection": [{"success": True}] * 2, "executionResultsOfRemoveFromSelection": []},
    )
    command = "elements_change_selection_of_elements"
    result = await archicad_call_tool(command, parameters(addElementsToSelection=incomplete_rows(3, missing=1)))
    assert result["summary"]["notSent"] == {"addElementsToSelection": 1}
    with pytest.raises(ToolError, match="None of the 2 rows for addElementsToSelection is complete"):
        await archicad_call_tool(command, parameters(addElementsToSelection=incomplete_rows(2, missing=2)))
    assert len(fake_archicad.calls) == 1


async def test_lists_matched_by_position_refuse_incomplete_rows(incomplete_rows, fake_archicad):
    fake_archicad.on_tapir_command("HighlightElements", {"success": True})
    arguments = {"highlightedColors": [[255, 0, 0, 255]] * 3, "nonHighlightedColor": [0, 0, 0, 0]}
    command = "elements_highlight_elements"
    with pytest.raises(ToolError, match="elements and highlightedColors by position, and 1 of the 3 rows for elements"):
        await archicad_call_tool(command, parameters(elements=incomplete_rows(3, missing=1), **arguments))
    assert not fake_archicad.calls
    await archicad_call_tool(command, parameters(elements=incomplete_rows(3, missing=0), **arguments))
    assert len(fake_archicad.calls) == 1


async def test_handle_preserves_warning_samples_and_bounds_grouped_errors(fake_archicad):
    fake_archicad.on_tapir_command(
        "GetMissingAttributes",
        {"missingAttributes": [], "warnings": ["Missing layer: " + "abcdef" * 200]},
    )
    warning = await archicad_call_tool("attributes_get_missing_attributes", parameters(), "handle")
    assert warning["notices"]["warnings"]["sample"].startswith("Missing layer")
    assert warning["notices"]["warnings"]["truncated"] is True

    elements = [item(i + 1) for i in range(12)]
    fake_archicad.on_tapir_command(
        "RefreshElements",
        {"executionResults": [failure(i + 1) for i in range(10)] + [failure(10)] * 2},
    )
    result = await archicad_call_tool(REFRESH, parameters(elements=elements))
    assert len(result["summary"]["errorGroups"]) == 8
    assert result["summary"]["omittedErrorGroups"] == 2
    assert result["summary"]["omittedErrors"] == 4


async def test_output_schema_and_references_are_opt_in_and_match_normalized_results():
    assert archicad_get_command_schema(DETAILS).model_dump().keys() == {"name", "input_schema", "returns"}
    details = get_command(DETAILS).output_schema
    # The output schema is Tapir's own; only field-selected partial items drop their required keys.
    assert "TapirResult" not in str(details)
    assert "required" not in details["$defs"]["DetailsOfElement"]
    # References are explained in the tool description, not repeated in every input schema.
    assert "TapirResultReference" not in str(archicad_get_command_schema(DETAILS).input_schema)


async def test_recursive_output_schema_keeps_upstream_refs_resolvable():
    schema = archicad_get_command_schema("navigator_get_navigator_item_tree", include_output=True).output_schema

    def refs(node):
        if isinstance(node, dict):
            if "$ref" in node:
                yield node["$ref"]
            for value in node.values():
                yield from refs(value)
        elif isinstance(node, list):
            for value in node:
                yield from refs(value)

    assert list(refs(schema))
    for pointer in refs(schema):
        target = schema
        for key in pointer.removeprefix("#/").split("/"):
            target = target[key.replace("~1", "/").replace("~0", "~")]
        assert target
    graph = {
        key: {pointer.rsplit("/", 1)[-1] for pointer in refs(definition)} for key, definition in schema["$defs"].items()
    }

    def circular(key, visited):
        return key in visited or any(circular(child, {*visited, key}) for child in graph[key])

    assert any(circular(key, set()) for key in graph)


@pytest.mark.parametrize(
    ("path", "message"),
    [
        (["rows"], r"at path \['rows'\]. The fields there: \['a', 'b'\]"),
        (["a", 5], "It is a list of 2, so give an index from 0"),
        (["b", "x"], "It is a single value"),
    ],
)
async def test_a_wrong_path_says_what_is_there(path, message):
    with pytest.raises(ToolError, match=message):
        select({"a": [1, 2], "b": "text"}, path)
