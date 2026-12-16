import asyncio
import json
import socket
from unittest.mock import MagicMock

import httpx
import pytest
import uvicorn
from mcp import Client, ClientSession
from mcp.client.sse import sse_client

from tapir_archicad_mcp.app import mcp


def get_free_port() -> int:
    """Finds an unused ephemeral port dynamically to prevent TCP port collisions."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 0))
        return s.getsockname()[1]


@pytest.fixture(autouse=True)
def mock_heavy_dependencies(monkeypatch):
    """
    Automatically mocks out Archicad connections
    so these tests can run safely on headless runner environments.
    """
    fake_multi_conn = MagicMock()
    fake_multi_conn.active = {}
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
async def test_live_tool_call_over_sse():
    """
    Spins up a real, live Uvicorn SSE server on a local TCP port and uses
    the official mcp client library to establish a session and call
    the 'discovery_list_active_archicads' tool over the network.
    """
    port = get_free_port()

    # Configure Uvicorn to run our SSE app
    app = mcp.sse_app()

    config = uvicorn.Config(app=app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)

    # Start the real server in the background of our current event loop
    server_task = asyncio.create_task(server.serve())
    # Wait briefly for the server to bind to the socket
    await asyncio.sleep(0.5)

    try:
        # Establish a real connection to the running server using the official MCP client SDK
        url = f"http://127.0.0.1:{port}/sse"
        async with sse_client(url) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                # Initialize the MCP connection session
                await session.initialize()

                # Execute 'discovery_list_active_archicads' via the live network
                result = await session.call_tool("discovery_list_active_archicads", arguments={})

                # Verify that we successfully received a response matching our mocked state
                assert result.is_error is False
                payload = json.loads(result.content[0].text)
                assert payload == {"activeInstances": [], "unavailableInstances": []}
    finally:
        # Cleanly signal the Uvicorn server to shutdown and wait for the task to exit
        server.should_exit = True
        await server_task


@pytest.mark.asyncio
async def test_live_streamable_http_server():
    """
    Launches a real, live Uvicorn server on a local TCP port and communicates
    with it using HTTP to prove the network stack is functional.
    """
    port = get_free_port()

    # Configure Uvicorn to run our Streamable HTTP app
    app = mcp.streamable_http_app()

    config = uvicorn.Config(app=app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)

    # Start the real server in the background of our current event loop
    server_task = asyncio.create_task(server.serve())
    # Wait briefly for the server to bind to the socket
    await asyncio.sleep(0.5)

    try:
        # Make a real HTTP network call over local loopback
        async with httpx.AsyncClient() as client:
            path = "/mcp"
            response = await client.post(f"http://127.0.0.1:{port}{path}", json={})
            # A 200, 400, or 406 proves the HTTP connection was successful and reached our MCPServer router
            assert response.status_code in [200, 400, 406]
    finally:
        # Cleanly signal the Uvicorn server to shutdown and wait for the task to exit
        server.should_exit = True
        await server_task


@pytest.mark.asyncio
async def test_live_sse_server():
    """
    Launches a real, live Uvicorn server and establishes an actual Server-Sent Events (SSE)
    stream connection over TCP to prove streaming network capability.
    """
    port = get_free_port()

    # Configure Uvicorn to run our SSE app
    app = mcp.sse_app()

    config = uvicorn.Config(app=app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)

    # Start the real server in the background of our current event loop
    server_task = asyncio.create_task(server.serve())
    # Wait briefly for the server to bind to the socket
    await asyncio.sleep(0.5)

    try:
        # Connect to the real local HTTP socket
        async with httpx.AsyncClient() as client:
            # We use client.stream() to safely connect to the infinite SSE endpoint
            async with client.stream("GET", f"http://127.0.0.1:{port}/sse") as response:
                assert response.status_code == 200
                assert "text/event-stream" in response.headers.get("content-type", "")
    finally:
        # Cleanly signal the Uvicorn server to shutdown and wait for the task to exit
        server.should_exit = True
        await server_task
