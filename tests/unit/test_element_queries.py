from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import UUID

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from multiconn_archicad.models.tapir import types as tapir
from multiconn_archicad.models.tapir.types import ElementId, ElementIdArrayItem
from multiconn_archicad.utilities.namespaces.elements import ElementUtilities
from multiconn_archicad.utilities.queries import Query
from multiconn_archicad.utilities.results.batch_results import BatchResult, BatchSlot
from payloads import archicad_call_tool

from tapir_archicad_mcp.tools.custom.functions import archicad_get_command_schema, archicad_list_commands
from tapir_archicad_mcp.tools.custom.result_tools import result_read

QUERY = {
    "schema_version": "1.0",
    "where": {"kind": "element_type", "test": {"kind": "element_type", "types": ["Wall", "Door"]}},
}


def element(number):
    return ElementIdArrayItem(elementId=ElementId(guid=UUID(int=number)))


def arguments(**params):
    return {"port": 19723, "params": {"query": deepcopy(QUERY), **params}}


@pytest.fixture
def query_api(fake_archicad):
    api = Mock()
    fake_archicad.unified = SimpleNamespace(utilities=SimpleNamespace(element=api))
    api.find_elements.return_value = [element(1)]
    return api


def test_discovery_schema_includes_query_tree_and_explicit_version(query_api):
    page = archicad_list_commands(keywords=["elements_query"]).result
    assert page.exact_matches[0].commands == ["elements_query"]
    schema = archicad_get_command_schema("elements_query").input_schema
    assert set(schema["properties"]) == {"port", "params"}
    assert set(schema["$defs"]["SerializedQuery"]["required"]) == {"schema_version", "where"}
    assert schema["$defs"]["ElementQueryParameters"]["additionalProperties"] is False
    for family in ("RealTest", "RealListTest"):
        description = schema["$defs"][family]["description"]
        assert "SI units" in description and "degrees" in description


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "kind, operand, parsed",
    [
        ("guid", "ABCDEFAB-1234-4234-8234-ABCDEFABCDEF", UUID("abcdefab-1234-4234-8234-abcdefabcdef")),
        ("integer_list", [9007199254740993, 2, 2], (9007199254740993, 2, 2)),
        ("real_list", [1.25, 2, 1.25], (1.25, 2.0, 1.25)),
    ],
)
async def test_property_operands_survive_mcp_validation_and_dispatch(query_api, kind, operand, parsed):
    request = arguments()
    request["params"]["query"]["where"] = {
        "kind": "property",
        "field_id": str(UUID(int=9)),
        "test": {"kind": kind, "operator": "is", "value": operand},
    }
    await archicad_call_tool("elements_query", request)
    query = query_api.find_elements.call_args.args[0]
    assert query.where.test.kind == kind
    assert query.where.test.value == parsed
    # Parsed UUIDs and tuple operands stay valid executable JSON.
    loaded = Query.model_validate_json(query.model_dump_json())
    assert loaded.model_dump(mode="json") == query.model_dump(mode="json")


@pytest.mark.asyncio
@pytest.mark.parametrize("params", [{}, {"elements": None}])
async def test_search_uses_find_elements(query_api, params):
    result = await archicad_call_tool("elements_query", arguments(**params), resultMode="inline")
    assert result["elements"] == [element(1).model_dump(mode="json")]
    query = query_api.find_elements.call_args.args[0]
    assert isinstance(query, Query)
    assert query.model_dump(mode="json") == QUERY
    query_api.filter_elements_by_query_result.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("empty", [False, True])
async def test_supplied_elements_preserve_matching_duplicates_and_omit_errors(query_api, empty):
    candidates = [] if empty else [element(1), element(2), element(1), element(3)]
    slots = (
        ()
        if empty
        else (
            BatchSlot.success(element(1)),
            BatchSlot.filtered(),
            BatchSlot.success(element(1)),
            BatchSlot.failure("read error"),
        )
    )
    query_api.filter_elements_by_query_result.return_value = BatchResult(slots)
    result = await archicad_call_tool(
        "elements_query", arguments(elements=[item.model_dump(mode="json") for item in candidates]), resultMode="inline"
    )
    assert result["elements"] == ([] if empty else [element(1).model_dump(mode="json")] * 2)
    assert query_api.filter_elements_by_query_result.call_args.args[0] == candidates
    query_api.find_elements.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["missing_version", "bad_kind", "extra_field", "bad_operand"])
async def test_invalid_queries_fail_before_execution(query_api, change):
    request = arguments()
    query = request["params"]["query"]
    if change == "missing_version":
        query.pop("schema_version")
    elif change == "bad_kind":
        query["where"]["kind"] = "invented"
    elif change == "extra_field":
        request["params"]["countOnly"] = True
    else:
        query["where"] = {
            "kind": "property",
            "field_id": str(UUID(int=9)),
            "test": {"kind": "integer", "operator": "is", "value": "three"},
        }
    with pytest.raises(ToolError):
        await archicad_call_tool("elements_query", request)
    query_api.find_elements.assert_not_called()


@pytest.mark.asyncio
async def test_query_wide_failure_remains_an_error(query_api):
    query_api.find_elements.side_effect = ValueError("where: unknown property GUID")
    with pytest.raises(ToolError, match="unknown property GUID"):
        await archicad_call_tool("elements_query", arguments())


@pytest.mark.asyncio
async def test_query_handle_reads_retained_matches_without_reexecution(query_api):
    query_api.find_elements.return_value = [element(i) for i in range(1, 102)]
    first = await archicad_call_tool("elements_query", arguments())
    assert first["summary"]["tables"]["elements"]["rows"] == 101
    read = (await result_read(first["resultHandle"], ["elements", 100])).structured_content
    assert read["entries"] == [{"path": ["elements", 100], "value": element(101).model_dump(mode="json")}]
    query_api.find_elements.assert_called_once()


@pytest.mark.asyncio
async def test_dispatch_runs_real_multiconn_nested_query(fake_archicad):
    api = Mock()
    api.read_header_metadata.return_value = SimpleNamespace(tapir_info=SimpleNamespace(version="2.0.0"))
    api.utilities.element = ElementUtilities(api)
    fake_archicad.unified = api
    api.tapir.element.get_elements_by_type.return_value = tapir.ElementsWithExecutionResults(
        elements=[element(1), element(1)]
    )
    api.tapir.element.filter_elements.side_effect = lambda elements, element_types: (
        elements if tapir.ElementType.WALL in element_types else []
    )
    wall = {"kind": "element_type", "test": {"kind": "element_type", "types": ["Wall"]}}
    door = {"kind": "element_type", "test": {"kind": "element_type", "types": ["Door"]}}
    request = arguments()
    request["params"]["query"]["where"] = {"kind": "any", "items": [{"kind": "all", "items": [wall, door]}, wall]}
    result = await archicad_call_tool("elements_query", request, resultMode="inline")
    assert result["elements"] == [element(1).model_dump(mode="json")]
    assert api.tapir.element.get_elements_by_type.call_args.args == (tapir.ElementType.WALL,)
    api.tapir.element.change_selection_of_elements.assert_not_called()
