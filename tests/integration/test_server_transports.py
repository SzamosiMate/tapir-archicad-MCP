import json
import os
import sys
from unittest.mock import MagicMock

import pytest
from mcp import Client, ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from tapir_archicad_mcp.app import mcp


@pytest.fixture(autouse=True)
def mock_heavy_dependencies(monkeypatch):
    """
    Automatically mocks out Archicad connections
    so these tests can run safely on headless runner environments.
    """
    fake_multi_conn = MagicMock()
    fake_multi_conn.open_port_headers = {}
    monkeypatch.setattr("tapir_archicad_mcp.app.MultiConn", lambda: fake_multi_conn)
    return fake_multi_conn


@pytest.mark.asyncio
async def test_menu_discovery_returns_usable_ids_and_requires_explicit_port(mock_heavy_dependencies):
    header = MagicMock(port=19723)
    mock_heavy_dependencies.open_port_headers[19723] = header
    key = {"commandId": 1311, "developerId": 0, "productId": 0}
    action = {
        "appCommandId": key,
        "text": "Label Selected Elements",
        "category": "06 Document",
        "isEnabled": False,
        "isChecked": False,
        "opensDialog": False,
    }
    component = {**action, "text": "Label Components of Selected Elements", "appCommandId": {**key, "commandId": 1312}}
    header.core.post_tapir_command.return_value = {"appCommands": [component, action]}
    async with Client(mcp) as client:
        args = {"groups": ["menu", "elements"], "keywords": ["label every selected element"]}
        error = await client.call_tool("archicad_list_commands", args)
        assert error.is_error and "port" in error.content[0].text
        page = await client.call_tool("archicad_list_commands", {**args, "port": 19723})
        hits = [hit for hit in page.structured_content["result"]["matches"] if hit["name"].startswith("menu_")]
        assert [hit["name"] for hit in hits] == ["menu_1311", "menu_1312"]
        name = hits[0]["name"]
        schema = await client.call_tool("archicad_get_command_schema", {"command_name": name})
        assert schema.structured_content["input_schema"]["required"] == ["port"]
        header.core.post_tapir_command.return_value = {"success": True}
        result = await client.call_tool("archicad_call_tool", {"name": name, "arguments": {"port": 19723}})
        assert result.structured_content == {"success": True}
        header.core.post_tapir_command.assert_called_with(command="ExecuteAppCommand", parameters={"appCommandId": key})


@pytest.mark.asyncio
async def test_tool_execution_in_memory():
    """
    Tests the application logic (tool discovery and execution) without network overhead.
    """
    async with Client(mcp) as client:
        # Check that tools are registered successfully
        tools = (await client.list_tools()).tools
        tool_names = [t.name for t in tools]
        assert "discovery_list_active_archicads" in tool_names

        # Execute a tool (hits our mock_heavy_dependencies fixture)
        result = await client.call_tool("discovery_list_active_archicads")
        assert result.structured_content == {"activeInstances": [], "unavailableInstances": []}
        assert result.content[0].text == '{"activeInstances":[],"unavailableInstances":[]}'


@pytest.mark.asyncio
async def test_command_discovery_exposes_and_continues_lexical_search():
    async with Client(mcp) as client:
        tools = (await client.list_tools()).tools
        discovery = next(tool for tool in tools if tool.name == "archicad_list_commands")
        assert set(discovery.input_schema["properties"]) == {"groups", "keywords", "query_id", "port"}
        assert "design_options" in discovery.description

        name = "keynotes_get_keynote_tree"
        first = await client.call_tool("archicad_list_commands", {"keywords": [name]})
        assert not first.is_error
        assert first.content[0].text == json.dumps(first.structured_content, ensure_ascii=False, separators=(",", ":"))
        page = first.structured_content["result"]
        assert page["exact_matches"] == [
            {"keyword_index": 0, "commands": [name], "remaining": 0, "exact_status": "found"}
        ]
        assert page["matches"] == []
        assert len(page["query_id"]) == 12

        args = {"groups": ["keynotes"], "keywords": ["keynote tree", "keynote tree"]}
        second = await client.call_tool("archicad_list_commands", {**args, "query_id": page["query_id"]})
        page = second.structured_content["result"]
        matches = [match for match in page["matches"] if match["name"] == name]
        assert len(matches) == 1
        assert matches[0]["description"]

        third = await client.call_tool("archicad_list_commands", {**args, "query_id": page["query_id"]})
        assert name not in {match["name"] for match in third.structured_content["result"]["matches"]}


@pytest.mark.asyncio
async def test_command_schema_response_uses_compact_json():
    async with Client(mcp) as client:
        result = await client.call_tool("archicad_get_command_schema", {"command_name": "elements_query"})

    assert not result.is_error
    assert "$defs" in result.structured_content["input_schema"]
    assert result.content[0].text == json.dumps(result.structured_content, ensure_ascii=False, separators=(",", ":"))


@pytest.mark.asyncio
async def test_the_installed_server_starts_and_answers(tmp_path):
    """Started like an MCP client starts it: nothing is replaced, and only the protocol may be on stdout."""
    home = {**os.environ, "HOME": str(tmp_path), "USERPROFILE": str(tmp_path)}
    start = "from tapir_archicad_mcp.server import main; main()"
    parameters = StdioServerParameters(command=sys.executable, args=["-c", start], env=home)
    async with stdio_client(parameters) as streams, ClientSession(*streams) as session:
        await session.initialize()
        assert "archicad_call_tool" in {tool.name for tool in (await session.list_tools()).tools}
        schema = await session.call_tool("archicad_get_command_schema", {"command_name": "elements_create_slabs"})
        assert schema.structured_content["name"] == "elements_create_slabs"
    assert list((tmp_path / ".tapir_mcp" / "logs").glob("*.log"))
