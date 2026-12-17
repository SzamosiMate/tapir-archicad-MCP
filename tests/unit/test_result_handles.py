import asyncio
from dataclasses import replace
from threading import Event
from uuid import UUID

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from multiconn_archicad.utilities.results.batch_results import BatchResult, BatchSlot
from payloads import archicad_call_tool, archicad_get_job
from pydantic import BaseModel

from tapir_archicad_mcp.jobs import JobSettings
from tapir_archicad_mcp.results.budget import ResultBudget
from tapir_archicad_mcp.results.contracts import CommandMetadata, Positional, Presentation
from tapir_archicad_mcp.results.delivery import Completion, ResultMode, delivery_reason
from tapir_archicad_mcp.results.model import Batch, StoredResult
from tapir_archicad_mcp.results.reading import ReadSelection
from tapir_archicad_mcp.tools.custom.functions import archicad_get_command_schema
from tapir_archicad_mcp.tools.custom.result_tools import result_read
from tapir_archicad_mcp.tools.tool_registry import register_tool_for_dispatch

pytestmark = pytest.mark.asyncio

DETAILS = "elements_get_details_of_elements"
REFRESH = "elements_refresh_elements"


def item(n, kind="element"):
    return {kind + "Id": {"guid": str(UUID(int=n))}}


def failure(n=1):
    return {"error": {"code": n, "message": "Unavailable item"}}


def parameters(**kwargs):
    return {"port": 19723, "params": kwargs}


async def values(response, *path):
    """Tapir's own items at a stored path, with gaps where a position was never sent."""
    read = await result_read(response["resultHandle"], ReadSelection(paths=[list(path)]), maxEntries=100)
    return [entry["value"] for entry in read.structured_content["entries"]]


def reference(response, *path, view=None):
    ref = {"$handle": response["resultHandle"]}
    if path:
        ref["path"] = list(path)
    if view:
        ref["view"] = view
    return ref


async def test_batch_chain_projects_failures_and_reuses_successful_inputs(fake_archicad):
    elements = [item(i) for i in range(1, 110)] + [item(1)]
    fake_archicad.on_tapir_command(
        "GetDetailsOfElements",
        {"detailsOfElements": [{**entry, "id": "Walls"} for entry in elements[:100]] + [failure()] * 10},
    )
    source = await archicad_call_tool(DETAILS, parameters(elements=elements), "handle")
    fake_archicad.on_tapir_command(
        "RefreshElements",
        {"executionResults": [{"success": True}] * 85 + [failure(7)] * 15},
    )
    result = await archicad_call_tool(REFRESH, parameters(elements=reference(source, "detailsOfElements")))
    assert result["summary"]["outcomes"] == {"success": 85, "failed": 15, "upstream_failed": 10, "filtered": 0}
    assert result["summary"]["errorGroups"][0]["count"] == 15
    assert fake_archicad.calls[-1] == ("RefreshElements", {"elements": elements[:100]})

    errors = (
        await result_read(result["resultHandle"], ReadSelection(view="errors"), maxEntries=100)
    ).structured_content
    assert [entry["path"] for entry in errors["entries"]] == [["executionResults", i] for i in range(85, 110)]
    assert errors["entries"][-1]["value"] == {"skipped": "upstream_failed"}
    assert errors["entries"][0]["value"] == failure(7)

    fake_archicad.on_tapir_command("GetDetailsOfElements", {"detailsOfElements": elements[:85]})
    chained = await archicad_call_tool(
        DETAILS,
        parameters(elements=reference(result, "executionResults", view="inputs")),
        "handle",
    )
    assert fake_archicad.calls[-1] == ("GetDetailsOfElements", {"elements": elements[:85]})
    assert chained["summary"]["outcomes"] == {"success": 85, "failed": 0, "upstream_failed": 25, "filtered": 0}
    assert len(fake_archicad.calls) == 3


async def test_write_input_view_extracts_identifiers_instead_of_acknowledgements(fake_archicad):
    inputs = [
        {**item(1), "infoString": "Keep"},
        {**item(2), "infoString": "Reject"},
        {**item(1), "infoString": "Duplicate"},
    ]
    fake_archicad.on_tapir_command(
        "SetElementInfoStrings", {"executionResults": [{"success": True}, failure(), {"success": True}]}
    )
    written = await archicad_call_tool("elements_set_element_info_strings", parameters(elements=inputs))
    with pytest.raises(ToolError, match="Resolved result references"):
        await archicad_call_tool(DETAILS, parameters(elements=reference(written, "executionResults")))
    assert len(fake_archicad.calls) == 1
    fake_archicad.on_tapir_command("GetDetailsOfElements", {"detailsOfElements": [item(1), item(1)]})
    read = await archicad_call_tool(DETAILS, parameters(elements=reference(written, view="inputs")))
    assert read["deliveryReason"] == "references"
    assert await values(read, "detailsOfElements") == [item(1), {"skipped": "upstream_failed"}, item(1)]
    assert fake_archicad.calls[-1][1]["elements"] == [item(1), item(1)]
    inspection = (await result_read(written["resultHandle"], ReadSelection(view="inputs"))).structured_content
    assert [entry["value"] for entry in inspection["entries"]] == inputs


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
    batch = Batch("elements", BatchResult(tuple(slots)))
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
    origin = _store_slots(job_store, [BatchSlot.failure("lost"), BatchSlot.success(item(1)), BatchSlot.filtered()])
    output = await archicad_call_tool(command, parameters(elements=reference(origin, "elements")))
    assert observed[0].elements == [item(1)]
    assert await values(output, "outcomes") == [
        {"skipped": "upstream_failed"},
        {"seen": item(1)},
        {"skipped": "filtered"},
    ]
    skipped = _store_slots(job_store, [BatchSlot.filtered(), BatchSlot.failure("lost")])
    output = await archicad_call_tool(command, parameters(elements=reference(skipped, "elements")))
    assert await values(output, "outcomes") == [{"skipped": "filtered"}, {"skipped": "upstream_failed"}]
    with pytest.raises(ToolError, match="never sent"):
        await archicad_call_tool(command, parameters(elements=[reference(output, "outcomes", 0)]))
    assert len(observed) == 1
    assert await archicad_call_tool(DETAILS, parameters(elements=[])) == {"detailsOfElements": []}
    assert not fake_archicad.calls


async def test_projection_cardinality_is_a_failed_job(fake_archicad):
    fake_archicad.on_tapir_command("GetDetailsOfElements", {"detailsOfElements": []})
    with pytest.raises(ToolError, match="Unexpected execution error"):
        await archicad_call_tool(DETAILS, parameters(elements=[item(1)]))
    handle = (await archicad_get_job())["jobs"][0]["jobHandle"]
    assert (await archicad_get_job(handle))["status"] == "failed"
    assert len(fake_archicad.calls) == 1


async def test_concurrent_calls_keep_source_positions_and_payloads_isolated(job_store, fake_archicad):
    left = _store_slots(job_store, [BatchSlot.success(item(1)), BatchSlot.failure("Left gap")])
    right = _store_slots(job_store, [BatchSlot.filtered(), BatchSlot.failure("Right gap"), BatchSlot.success(item(2))])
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
        {"skipped": "filtered"},
        {"skipped": "upstream_failed"},
        {"success": True},
    ]
    assert sorted(args["elements"][0]["elementId"]["guid"] for _, args in observed) == [
        item(1)["elementId"]["guid"],
        item(2)["elementId"]["guid"],
    ]
    assert all(set(args) == {"elements"} for _, args in observed)


async def test_unaligned_creation_exposes_output_errors_and_forwards_only_returned_ids(fake_archicad):
    fake_archicad.on_tapir_command("CreateSlabs", {"elements": [item(1), failure(9), item(2)]})
    # The contract deliberately makes no claim about the origins of those IDs.
    source = await archicad_call_tool("elements_create_slabs", parameters(slabsData=[]))
    assert source["summary"]["errorGroups"][0]["code"] == 9
    assert source["summary"]["outcomes"]["failed"] == 1
    data = (await result_read(source["resultHandle"], ReadSelection(paths=[["elements", 1]]))).structured_content
    assert data["entries"][0]["value"] == failure(9)
    errors = (await result_read(source["resultHandle"], ReadSelection(view="errors"))).structured_content
    assert errors["entries"] == [{"path": ["elements", 1], "value": failure(9)}]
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
        fake_archicad.on_tapir_command("GetAddOnVersion", {"version": "2"})
        await archicad_call_tool("app_get_add_on_version", {"port": 19723}, "handle")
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


async def test_bounded_large_text_and_selection_specific_continuation(job_store, fake_archicad):
    job_store.settings = replace(job_store.settings, result_budget=ResultBudget(1600, 1600))
    text = "ő🙂<|endoftext|>" * 100
    fake_archicad.on_tapir_command("GetAddOnVersion", {"version": text, "other": 2})
    result = await archicad_call_tool("app_get_add_on_version", {"port": 19723}, "inline")
    assert result["deliveryReason"] == "byte_limit"
    selection = ReadSelection(paths=[["version"], ["other"]])
    current = None
    chunks = []
    other = None
    while True:
        page = await result_read(result["resultHandle"], selection, maxEntries=5, continuation=current)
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
            await result_read(result["resultHandle"], ReadSelection(paths=[["version"]]), continuation=current)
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
    assert delivery_reason(root, prefer, ResultMode.AUTO, ResultBudget()) == "command_preference"
    assert delivery_reason(root, prefer, ResultMode.INLINE, ResultBudget()) is None
    assert delivery_reason({**root, "dryRun": True}, prefer, ResultMode.AUTO, ResultBudget()) is None


async def test_count_only_variant_stays_inline_but_identifier_results_use_handle(fake_archicad):
    command = "elements_get_elements_by_criteria"
    fake_archicad.on_tapir_command("GetElementsByCriteria", {"count": 3})
    assert await archicad_call_tool(command, parameters(countOnly=True)) == {"count": 3}
    fake_archicad.on_tapir_command("GetElementsByCriteria", {"count": 1, "elements": [item(1)]})
    result = await archicad_call_tool(command, parameters())
    assert result["summary"]["itemCount"] == 1 and result["notices"]["count"] == 1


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
    assert archicad_get_command_schema(DETAILS).model_dump().keys() == {"name", "input_schema"}
    details = archicad_get_command_schema(DETAILS, include_output=True)
    # The output schema is Tapir's own; only field-selected partial items drop their required keys.
    assert "TapirResult" not in str(details.output_schema)
    assert "required" not in details.output_schema["$defs"]["DetailsOfElement"]
    # References are explained in the tool description, not repeated in every input schema.
    assert "TapirResultReference" not in str(details.input_schema)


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
