from unittest.mock import Mock

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from payloads import archicad_call_tool

from tapir_archicad_mcp.tools.custom.result_tools import result_read
from tapir_archicad_mcp.tools.tool_registry import register_tool_for_dispatch

GUID = "12345678-1234-1234-1234-123456789012"
pytestmark = pytest.mark.asyncio


def _elements(count: int, prefix: str = "element") -> list[dict]:
    return [{"elementId": {"guid": f"{prefix}-{index:03d}"}} for index in range(count)]


async def test_generated_read_tool_dispatches_and_preserves_raw_result(fake_archicad):
    """
    A generated read command (GetSelectedElements) must dispatch to Tapir
    and return Archicad's result without response-schema validation.
    """
    fake_archicad.on_tapir_command(
        "GetSelectedElements",
        {
            "elements": [{"elementId": {"guid": GUID}}],
            "futureField": {"value": None},
        },
    )

    result = await archicad_call_tool(
        "elements_get_selected_elements", {"port": fake_archicad.port}, resultMode="inline"
    )

    assert result["elements"] == [{"elementId": {"guid": GUID}}]
    assert result["futureField"] == {"value": None}
    assert fake_archicad.calls[0][0] == "GetSelectedElements"


async def test_official_commands_are_posted_to_the_official_api(fake_archicad):
    fake_archicad.core.post_command = Mock(return_value={"available": True})
    params = {"addOnCommandId": {"commandNamespace": "TapirCommand", "commandName": "GetAddOnVersion"}}

    result = await archicad_call_tool("dev_is_add_on_command_available", {"port": 19723, "params": params})

    assert result == {"available": True}
    fake_archicad.core.post_command.assert_called_once_with(command="API.IsAddOnCommandAvailable", parameters=params)
    assert not fake_archicad.calls


async def test_a_command_needs_something_to_run():
    with pytest.raises(ValueError, match="needs a handler or an identity"):
        register_tool_for_dispatch(name="test_nothing_to_run", title="T", description="D")


async def test_a_dry_run_is_answered_directly_and_a_real_deletion_is_not(fake_archicad):
    folders = {"attributeFolders": [{"attributeType": "Layer", "path": ["Unused"]}]}
    for dry_run in (True, False):
        params = {**folders, "dryRun": dry_run}
        response = {"executionResults": [{"success": True}], "dryRun": dry_run}
        fake_archicad.on_tapir_command("DeleteAttributeFolders", response)
        result = await archicad_call_tool("attributes_delete_attribute_folders", {"port": 19723, "params": params})
        assert fake_archicad.calls[-1] == ("DeleteAttributeFolders", params)
        assert (result == response) is dry_run and ("resultHandle" in result) is not dry_run


async def test_element_table_is_one_snapshot_read_by_handle(fake_archicad):
    rows = [[f"element-{index}", str(index)] for index in range(101)]
    metadata = {"columns": ["guid", "id"], "totalRowCount": 202, "nextOffset": 101}
    fake_archicad.on_tapir_command("GetElementTable", {"rows": rows, **metadata})
    params = {"columns": [{"field": "ElementID"}], "offset": 0, "limit": 101}

    stored = await archicad_call_tool(
        "elements_get_element_table", {"port": fake_archicad.port, "params": params}, resultMode="handle"
    )
    # Inside a row the values are the entries, so a row is read cell by cell.
    read = (await result_read(stored["resultHandle"], ["rows", 100])).structured_content

    # The upstream offset stays the caller's to advance; reading never re-executes.
    assert stored["notices"] == {"columns": ["guid", "id"], "totalRowCount": 202, "nextOffset": 101}
    assert [entry["value"] for entry in read["entries"]] == rows[100]
    assert fake_archicad.calls == [("GetElementTable", params)]


async def test_upstream_command_catalog_is_not_discoverable(fake_archicad):
    from tapir_archicad_mcp.tools.custom.functions import archicad_get_command_schema, archicad_list_commands

    page = archicad_list_commands(keywords=["app_get_commands"]).result
    assert page.exact_matches[0].exact_status == "missing"
    assert "app_get_commands" not in {match.name for match in page.matches}
    with pytest.raises(ToolError, match="not found"):
        archicad_get_command_schema("app_get_commands")


async def test_result_reads_pin_the_snapshot_without_reexecuting(fake_archicad):
    fake_archicad.on_tapir_command("GetSelectedElements", {"elements": _elements(250)})
    first = await archicad_call_tool("elements_get_selected_elements", {"port": 19723})
    handle = first["resultHandle"]
    fake_archicad.on_tapir_command("GetSelectedElements", {"elements": _elements(2, "other")})
    second = await archicad_call_tool("elements_get_selected_elements", {"port": 19723})
    assert handle != second["resultHandle"]
    page = (await result_read(handle, ["elements"], maxEntries=100)).structured_content
    assert page["entries"][99] == {"path": ["elements", 99], "value": _elements(250)[99]}
    for _ in range(2):
        following = (await result_read(handle, ["elements"], continuation=page["continuation"])).structured_content
        assert following["entries"][0] == {"path": ["elements", 100], "value": _elements(250)[100]}
        assert following["truncated"]
    assert len(fake_archicad.calls) == 2


async def test_bulk_validation_error_is_grouped_and_omits_input(fake_archicad, caplog):
    slabs = [{"level": "secret-level"} for _ in range(500)]

    with pytest.raises(ToolError) as raised:
        await archicad_call_tool("elements_create_slabs", {"port": fake_archicad.port, "params": {"slabsData": slabs}})

    message = str(raised.value)
    assert "secret-level" not in message
    assert "secret-level" not in caplog.text
    assert len(message.splitlines()) <= 8
    assert fake_archicad.calls == []


@pytest.mark.parametrize(
    ("name", "arguments"),
    [
        ("app_get_add_on_version", {"port": 19723, "unexpected": True}),
        ("elements_create_slabs", {"port": 19723, "slabsData": []}),
        ("elements_create_slabs", {"port": 19723}),
        ("app_get_add_on_version", {"port": 19723, "params": {}}),
        ("elements_create_slabs", {"port": 19723, "params": {"slabsData": [], "inventedField": True}}),
        ("app_get_add_on_version", {"port": True}),
        ("app_get_add_on_version", {"port": 19722}),
        ("app_get_add_on_version", {"port": 19744}),
    ],
)
async def test_invalid_command_envelopes_are_rejected_before_transport(fake_archicad, name, arguments):
    with pytest.raises(ToolError, match="Invalid arguments provided"):
        await archicad_call_tool(name, arguments)

    assert fake_archicad.calls == []


async def test_port_string_is_coerced_and_dispatched(fake_archicad):
    fake_archicad.on_tapir_command("GetAddOnVersion", {"version": "1.0.0"})

    result = await archicad_call_tool("app_get_add_on_version", {"port": str(fake_archicad.port)})

    assert result == {"version": "1.0.0"}
    assert fake_archicad.calls[0][0] == "GetAddOnVersion"


async def test_inactive_in_range_port_is_rejected_before_transport(fake_archicad):
    with pytest.raises(ToolError, match="19724.*not an active Archicad connection"):
        await archicad_call_tool("app_get_add_on_version", {"port": 19724})

    assert fake_archicad.calls == []


async def test_aliased_parameter_is_sent_under_its_api_name(fake_archicad):
    """
    Parameters whose name collides with a pydantic BaseModel member are
    generated as '<name>_' with an alias. The request must go out under the
    alias, otherwise Archicad rejects the unknown field (see issue #27).
    """
    fake_archicad.on_tapir_command("MoveElements", {"executionResults": []})

    await archicad_call_tool(
        "elements_move_elements",
        {
            "port": fake_archicad.port,
            "params": {
                "elementsWithMoveVectors": [
                    {
                        "elementId": {"guid": GUID},
                        "moveVector": {"x": 1.0, "y": 0.0, "z": 0.0},
                        "copy": True,
                    }
                ]
            },
        },
    )

    _, parameters = fake_archicad.calls[0]
    moved = parameters["elementsWithMoveVectors"][0]
    assert "copy" in moved, f"expected the alias 'copy' in the payload, got {sorted(moved)}"
    assert "copy_" not in moved
    assert moved["copy"] is True
