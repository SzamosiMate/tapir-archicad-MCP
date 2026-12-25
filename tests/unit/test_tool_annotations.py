import json
from pathlib import Path

from tapir_archicad_mcp.app import mcp
from tapir_archicad_mcp.tools.custom import functions  # noqa: F401  registers the MCP tools

# openWorldHint differs across the read-only tools: discovery reaches out to
# whatever Archicad instances happen to be running, while the other two read
# the command catalogue compiled into this package.
READ_ONLY_TOOLS = {
    "discovery_list_active_archicads": True,
    "archicad_list_commands": False,
    "archicad_get_command_schema": False,
    "archicad_get_job": False,
    "result_read": False,
    "result_transform": False,
}


def _tools_by_name() -> dict:
    return {tool.name: tool for tool in mcp._tool_manager.list_tools()}


def test_discovery_and_schema_tools_are_read_only():
    tools = _tools_by_name()
    for name, open_world in READ_ONLY_TOOLS.items():
        annotations = tools[name].annotations
        assert annotations is not None, f"{name} has no annotations"
        assert annotations.read_only_hint is True, name
        assert annotations.destructive_hint is False, name
        assert annotations.idempotent_hint is True, name
        assert annotations.open_world_hint is open_world, name


def test_saving_can_replace_a_file():
    annotations = _tools_by_name()["result_save"].annotations
    assert annotations.read_only_hint is False
    assert annotations.destructive_hint is True
    assert annotations.open_world_hint is False


def test_call_tool_is_write_delete():
    annotations = _tools_by_name()["archicad_call_tool"].annotations
    assert annotations is not None
    assert annotations.read_only_hint is False
    assert annotations.destructive_hint is True
    assert annotations.idempotent_hint is False
    assert annotations.open_world_hint is True


def test_the_bundle_lists_the_same_tools_as_the_server():
    manifest = json.loads((Path(__file__).parents[2] / "manifest.json").read_text(encoding="utf-8"))
    assert {tool["name"] for tool in manifest["tools"]} == _tools_by_name().keys()
