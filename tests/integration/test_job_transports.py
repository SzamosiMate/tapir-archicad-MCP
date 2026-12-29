"""Exercise cancellation and recovery through real MCP transports, without Archicad."""

import asyncio
import json
import socket
import sys
from contextlib import AsyncExitStack, asynccontextmanager
from threading import Event
from types import SimpleNamespace
from typing import Literal

import httpx2
import pytest
import uvicorn
from mcp import Client, ClientSession, MCPError
from mcp.client.extension import ClientExtension, ResultClaim
from mcp.client.sse import sse_client
from mcp.client.stdio import StdioServerParameters, stdio_client
from mcp.client.streamable_http import streamable_http_client
from mcp.types import CallToolResult, Request, RequestParams, Result
from multiconn_archicad.errors import AddOnCommandUnavailable, APIConnectionError, TapirCommandError
from pydantic import ConfigDict

from tapir_archicad_mcp.app import mcp
from tapir_archicad_mcp.context import job_store_instance
from tapir_archicad_mcp.jobs import JobSettings, JobStore
from tapir_archicad_mcp.middleware import BearerTokenMiddleware
from tapir_archicad_mcp.tools.tool_registry import register_tool_for_dispatch

COMMAND = "test_job_transport_command"
ARGUMENTS = {"name": COMMAND, "arguments": {"port": 19723}}


def payload(result):
    assert not result.is_error
    return json.loads(result.content[0].text)


async def completed_response(session, handle):
    async with asyncio.timeout(3):
        while True:
            response = payload(await session.call_tool("archicad_get_job", {"job_handle": handle}))
            if response["status"] != "running":
                return response


@pytest.fixture
def worker(monkeypatch):
    entered, release = Event(), Event()
    calls = []

    def execute(conn_header):
        calls.append(conn_header)
        entered.set()
        if not release.wait(10):
            raise RuntimeError("Test worker was not released.")
        return {"dispatchCount": len(calls)}

    register_tool_for_dispatch(execute, name=COMMAND, title="Test", description="Test-only blocking command")
    fake = SimpleNamespace(open_port_headers={19723: object()})
    monkeypatch.setattr("tapir_archicad_mcp.app.MultiConn", lambda: fake)
    monkeypatch.setattr("tapir_archicad_mcp.app.job_settings", JobSettings(async_threshold_seconds=0.5))
    yield entered, release, calls
    release.set()


@asynccontextmanager
async def live_server(transport, token=None):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    app = mcp.sse_app() if transport == "sse" else mcp.streamable_http_app()
    if token:
        app = BearerTokenMiddleware(app, token)
    server = uvicorn.Server(uvicorn.Config(app=app, host="127.0.0.1", port=port, log_level="error"))
    task = asyncio.create_task(server.serve())
    try:
        async with asyncio.timeout(5):
            while not server.started:
                if task.done():
                    await task
                    raise RuntimeError("Server exited before startup")
                await asyncio.sleep(0.01)
        endpoint = "/sse" if transport == "sse" else "/mcp"
        yield f"http://127.0.0.1:{port}{endpoint}"
    finally:
        server.should_exit = True
        await task


@asynccontextmanager
async def connect_session(url, transport, token=None):
    headers = {"Authorization": f"Bearer {token}"} if token else None
    async with AsyncExitStack() as stack:
        if transport == "sse":
            connection = sse_client(url, headers=headers)
        else:
            client = await stack.enter_async_context(httpx2.AsyncClient(headers=headers))
            connection = streamable_http_client(url, http_client=client)
        streams = await stack.enter_async_context(connection)
        session = await stack.enter_async_context(ClientSession(streams[0], streams[1]))
        await session.initialize()
        yield session


@asynccontextmanager
async def live_session(transport):
    async with live_server(transport) as url, connect_session(url, transport) as session:
        yield session


async def exercise_recovery(session, admitted, release):
    request = asyncio.create_task(session.call_tool("archicad_call_tool", arguments=ARGUMENTS))
    try:
        await admitted()
        assert not request.done(), "The initial response must be lost before promotion"
        request.cancel()
        with pytest.raises(asyncio.CancelledError):
            await request
        jobs = payload(await session.call_tool("archicad_get_job", {}))["jobs"]
        assert len(jobs) == 1 and jobs[0]["status"] == "running"
        assert jobs[0]["command"] == COMMAND
        assert jobs[0]["argumentsPreview"] == '{"port":19723}'
        handle = jobs[0]["jobHandle"]
        poll = asyncio.create_task(session.call_tool("archicad_get_job", {"job_handle": handle}))
        await asyncio.sleep(0.02)
        assert not poll.done()
        poll.cancel()
        with pytest.raises(asyncio.CancelledError):
            await poll
        await release()
        completed = await completed_response(session, handle)
        assert completed == {"jobHandle": handle, "status": "completed", "result": {"dispatchCount": 1}}
        assert payload(await session.call_tool("archicad_get_job", {"job_handle": handle})) == completed
        # A subsequent fast execution still returns the raw result and is listed.
        assert payload(await session.call_tool("archicad_call_tool", arguments=ARGUMENTS)) == {"dispatchCount": 2}
        assert len(payload(await session.call_tool("archicad_get_job", {}))["jobs"]) == 2
    finally:
        request.cancel()
        await release()


@pytest.mark.asyncio
@pytest.mark.parametrize("transport", ["sse", "streamable-http"])
async def test_cancelled_execution_and_poll_recover_over_http(worker, transport):
    entered, release_event, calls = worker

    async def admitted():
        assert await asyncio.to_thread(entered.wait, 3)

    async def release():
        release_event.set()

    async with live_session(transport) as session:
        await exercise_recovery(session, admitted, release)
    assert len(calls) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("transport", ["sse", "streamable-http"])
async def test_jobs_survive_other_clients_and_reconnect_with_no_clients(worker, monkeypatch, transport):
    token = "test-secret"
    entered, release, calls = worker
    monkeypatch.setattr("tapir_archicad_mcp.app.job_settings", JobSettings(async_threshold_seconds=0.01))
    async with live_server(transport, token) as url:
        async with httpx2.AsyncClient() as stranger:
            assert (await stranger.get(url)).status_code == 401
        try:
            async with connect_session(url, transport, token) as first:
                promoted = payload(await first.call_tool("archicad_call_tool", {**ARGUMENTS, "resultMode": "handle"}))
                handle = promoted["jobHandle"]
                assert entered.is_set()
                async with connect_session(url, transport, token) as second:
                    try:
                        for session in (first, second):
                            jobs = payload(await session.call_tool("archicad_get_job", {}))["jobs"]
                            assert [job["jobHandle"] for job in jobs] == [handle]
                            assert jobs[0]["status"] == "running"
                    except BaseException:
                        release.set()
                        raise
                assert payload(await first.call_tool("archicad_get_job", {}))["jobs"][0]["jobHandle"] == handle
            # Finish while the application has no connected clients.
            release.set()
            async with connect_session(url, transport, token) as reconnected:
                finished = await completed_response(reconnected, handle)
                assert finished["jobHandle"] == handle and finished["status"] == "completed"
                assert "result" not in finished and finished["resultHandle"].startswith("result:")
                retained = payload(
                    await reconnected.call_tool(
                        "result_read",
                        {
                            "resultHandle": finished["resultHandle"],
                            "path": ["dispatchCount"],
                        },
                    )
                )
                assert retained["entries"] == [{"path": ["dispatchCount"], "value": 1}]
                transformed = payload(
                    await reconnected.call_tool(
                        "result_transform",
                        {
                            "tables": {"job": {"$handle": finished["resultHandle"]}},
                            "sql": "select dispatchCount + 1 as next from job",
                        },
                    )
                )
                while transformed["status"] == "running":
                    transformed = await completed_response(reconnected, transformed["jobHandle"])
                assert transformed["summary"]["preview"] == [{"next": 2}]
        finally:
            release.set()
    assert len(calls) == 1
    with pytest.raises(LookupError):
        job_store_instance.get()


@pytest.mark.asyncio
@pytest.mark.parametrize("transport", ["sse", "streamable-http"])
async def test_expected_job_errors_reach_http_clients(worker, monkeypatch, transport):
    _, release, calls = worker
    now = [1.0]
    monkeypatch.setattr(
        "tapir_archicad_mcp.app.job_settings", JobSettings(async_threshold_seconds=0.01, job_ttl_seconds=1)
    )
    monkeypatch.setattr(
        "tapir_archicad_mcp.app.JobStore",
        lambda settings: JobStore(settings, max_workers=1, clock=lambda: now[0]),
    )
    async with live_session(transport) as session:
        try:
            for name, arguments, expected in [
                ("archicad_get_job", {"job_handle": "job:missing"}, "archicad_get_job()"),
                ("archicad_get_command_schema", {"command_name": "invented"}, "archicad_list_commands"),
                ("archicad_call_tool", {"name": "invented", "arguments": {"port": 19723}}, "not found in registry"),
                (
                    "archicad_call_tool",
                    {"name": COMMAND, "arguments": {"port": 19723, "extra": True}},
                    "Invalid arguments",
                ),
                ("result_read", {"resultHandle": "result:forged"}, "Unknown or expired resultHandle"),
                (
                    "result_transform",
                    {"tables": {"t": {"$handle": "result:forged"}}, "sql": "select 1"},
                    "Unknown or expired resultHandle",
                ),
            ]:
                error = await session.call_tool(name, arguments)
                assert error.is_error and expected in error.content[0].text
            promoted = payload(await session.call_tool("archicad_call_tool", ARGUMENTS))
            busy = await session.call_tool("archicad_call_tool", ARGUMENTS)
            assert busy.is_error and "Server busy" in busy.content[0].text
            release.set()
            handle = promoted["jobHandle"]
            await completed_response(session, handle)
            now[0] += 1
            job_store_instance.get().prune()
            expired = await session.call_tool("archicad_get_job", {"job_handle": handle})
            assert expired.is_error and "Unknown or expired job_handle" in expired.content[0].text
        finally:
            release.set()
    assert len(calls) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "error,expected",
    [
        (AddOnCommandUnavailable("Unknown Add-On command."), "upgrade Tapir"),
        (APIConnectionError("Connection lost"), "Connection lost"),
        (TapirCommandError("Rejected", 7), "Rejected"),
        (RuntimeError("private internal detail"), "Unexpected execution error"),
    ],
)
async def test_immediate_errors_expose_expected_messages_and_hide_unexpected_details(worker, error, expected):
    def execute(conn_header):
        raise error

    register_tool_for_dispatch(execute, name=COMMAND, title="Test", description="Test-only failing command")
    async with Client(mcp) as client:
        result = await client.call_tool("archicad_call_tool", ARGUMENTS)
        assert result.is_error and expected in result.content[0].text
        assert "private internal detail" not in result.content[0].text
        jobs = payload(await client.call_tool("archicad_get_job", {}))["jobs"]
        failed = payload(await client.call_tool("archicad_get_job", {"job_handle": jobs[0]["jobHandle"]}))
        assert failed["status"] == "failed"
        assert "private internal detail" not in failed["error"]["message"]
        if isinstance(error, APIConnectionError):
            assert "outcome may be unknown" in failed["error"]["message"]
        if isinstance(error, TapirCommandError):
            assert failed["error"]["code"] == 7


@pytest.mark.asyncio
async def test_slow_promotion_and_concurrent_polls_dispatch_once_through_mcp_client(worker, monkeypatch):
    entered, release, calls = worker
    monkeypatch.setattr("tapir_archicad_mcp.app.job_settings", JobSettings(async_threshold_seconds=0.01))
    async with Client(mcp) as client:
        try:
            promoted = payload(await client.call_tool("archicad_call_tool", arguments=ARGUMENTS))
            assert promoted["status"] == "running"
            assert entered.is_set()
            release.set()
            handle = promoted["jobHandle"]
            first, second = await asyncio.gather(completed_response(client, handle), completed_response(client, handle))
            assert first == second == {"jobHandle": handle, "status": "completed", "result": {"dispatchCount": 1}}
        finally:
            release.set()
    assert len(calls) == 1


class TaskParams(RequestParams):
    task_id: str


class TaskRequest(Request[TaskParams, str]):
    name_param = "taskId"


class CreatedTask(Result):
    result_type: Literal["task"] = "task"
    task_id: str
    status: str
    ttl_ms: int | None
    poll_interval_ms: int


class TaskState(Result):
    model_config = ConfigDict(extra="allow")


class TasksClient(ClientExtension):
    """Hands a created task to the test instead of following it."""

    identifier = "io.modelcontextprotocol/tasks"

    def claims(self):
        async def resolve(task, _context):
            return CallToolResult(content=[], structured_content={"task": task.model_dump()})

        return [ResultClaim(result_type="task", model=CreatedTask, resolve=resolve)]


async def task_request(client, method, task_id):
    request = TaskRequest(method=method, params=TaskParams(task_id=task_id))
    return (await client.session.send_request(request, TaskState)).model_dump(by_alias=True)


async def finished_task(client, task_id):
    async with asyncio.timeout(3):
        while (task := await task_request(client, "tasks/get", task_id))["status"] == "working":
            await asyncio.sleep(0.01)
    return task


@pytest.fixture
def task_settings(monkeypatch):
    # A client without tasks would wait much longer than these tests take.
    settings = JobSettings(async_threshold_seconds=30, task_threshold_seconds=0.05)
    monkeypatch.setattr("tapir_archicad_mcp.app.job_settings", settings)


@asynccontextmanager
async def tasks_client(transport):
    if transport == "in-process":
        async with Client(mcp, extensions=[TasksClient()]) as client:
            yield client
    else:
        async with live_server(transport) as url, Client(url, extensions=[TasksClient()]) as client:
            yield client


@pytest.mark.asyncio
@pytest.mark.parametrize("transport", ["in-process", "streamable-http"])
async def test_slow_command_becomes_a_task_that_delivers_its_result(worker, task_settings, transport):
    _, release, calls = worker
    async with tasks_client(transport) as client:
        try:
            created = (await client.call_tool("archicad_call_tool", ARGUMENTS)).structured_content["task"]
            assert created["status"] == "working" and created["ttl_ms"] is None and created["poll_interval_ms"] == 2000
            handle = created["task_id"]
            running = await task_request(client, "tasks/get", handle)
            assert running["resultType"] == "complete" and running["statusMessage"] == f"{COMMAND} is running"
            # Acknowledged, but the command is already with Archicad.
            await task_request(client, "tasks/cancel", handle)
            await task_request(client, "tasks/update", handle)
            release.set()
            task = await finished_task(client, handle)
            assert task["status"] == "completed" and task["ttlMs"] >= 86_400_000
            assert not task["result"].get("isError")
            assert json.loads(task["result"]["content"][0]["text"]) == {"dispatchCount": 1}
            # The job store knows it under the same handle, and a fast command still answers directly.
            assert payload(await client.call_tool("archicad_get_job", {"job_handle": handle}))["status"] == "completed"
            assert payload(await client.call_tool("archicad_call_tool", ARGUMENTS)) == {"dispatchCount": 2}
        finally:
            release.set()
    assert len(calls) == 2


@pytest.mark.asyncio
async def test_failed_command_is_a_completed_task_with_an_error_result(worker, task_settings):
    _, release, _ = worker

    def execute(conn_header):
        release.wait(10)
        raise TapirCommandError("Rejected", 7)

    register_tool_for_dispatch(execute, name=COMMAND, title="Test", description="Test-only failing command")
    async with tasks_client("in-process") as client:
        created = (await client.call_tool("archicad_call_tool", ARGUMENTS)).structured_content["task"]
        release.set()
        task = await finished_task(client, created["task_id"])
        assert task["status"] == "completed" and task["result"]["isError"]
        assert "Rejected" in task["result"]["content"][0]["text"]


@pytest.mark.asyncio
@pytest.mark.parametrize("options", [{}, {"mode": "legacy", "extensions": [TasksClient()]}])
async def test_client_without_tasks_gets_a_job_handle(worker, monkeypatch, options):
    _, release, _ = worker
    settings = JobSettings(async_threshold_seconds=0.05, task_threshold_seconds=30)
    monkeypatch.setattr("tapir_archicad_mcp.app.job_settings", settings)
    async with Client(mcp, **options) as client:
        promoted = payload(await client.call_tool("archicad_call_tool", ARGUMENTS))
        assert promoted["status"] == "running" and promoted["jobHandle"].startswith("job:")
        with pytest.raises(MCPError) as error:
            await task_request(client, "tasks/get", promoted["jobHandle"])
        # Missing capability, or an unknown method on an older connection.
        assert error.value.code == (-32601 if options else -32021)
        release.set()


@pytest.mark.asyncio
async def test_unknown_task_is_an_invalid_parameter(worker, task_settings):
    async with tasks_client("in-process") as client:
        for method in ("tasks/get", "tasks/cancel", "tasks/update"):
            with pytest.raises(MCPError) as error:
                await task_request(client, method, "job:missing")
            assert error.value.code == -32602


STDIO_SERVER = """
from threading import Event
from types import SimpleNamespace
import tapir_archicad_mcp.model_configuration
import tapir_archicad_mcp.app as app
from tapir_archicad_mcp.jobs import JobSettings
from tapir_archicad_mcp.tools.tool_registry import register_tool_for_dispatch

release = Event()
calls = []
def execute(conn_header):
    calls.append(conn_header)
    if not release.wait(10):
        raise RuntimeError("Test worker was not released")
    return {"dispatchCount": len(calls)}

register_tool_for_dispatch(execute, name="test_job_transport_command", title="Test", description="Test")
app.MultiConn = lambda: SimpleNamespace(open_port_headers={19723: object()})
app.job_settings = JobSettings(async_threshold_seconds=2)
@app.mcp.tool(name="test_release_worker")
async def release_worker() -> dict:
    release.set()
    return {}
app.mcp.run(transport="stdio")
"""


@pytest.mark.asyncio
async def test_cancelled_execution_and_poll_recover_over_stdio():
    parameters = StdioServerParameters(command=sys.executable, args=["-c", STDIO_SERVER])
    async with (
        stdio_client(parameters) as streams,
        ClientSession(streams[0], streams[1]) as session,
    ):
        await session.initialize()

        async def admitted():
            async with asyncio.timeout(1.5):
                while not payload(await session.call_tool("archicad_get_job", {}))["jobs"]:
                    await asyncio.sleep(0.01)

        async def release():
            await session.call_tool("test_release_worker", {})

        await exercise_recovery(session, admitted, release)


# What Claude Desktop puts on its calls, although it opened the connection with the older handshake.
ENVELOPE = {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientInfo": {"name": "test", "version": "1"},
    "io.modelcontextprotocol/clientCapabilities": {},
}


@pytest.mark.asyncio
@pytest.mark.parametrize("transport", ["stdio", "sse", "streamable-http"])
async def test_calls_of_the_newer_protocol_are_answered_after_the_older_handshake(transport, worker):
    async with AsyncExitStack() as stack:
        if transport == "stdio":
            parameters = StdioServerParameters(command=sys.executable, args=["-c", STDIO_SERVER])
            streams = await stack.enter_async_context(stdio_client(parameters))
            session = await stack.enter_async_context(ClientSession(streams[0], streams[1]))
            await session.initialize()
        else:
            session = await stack.enter_async_context(live_session(transport))
        for _ in range(2):
            assert payload(await session.call_tool("archicad_get_job", {}, meta=ENVELOPE)) == {"jobs": []}


@pytest.mark.asyncio
async def test_stdio_client_of_the_newer_protocol_keeps_it():
    parameters = StdioServerParameters(command=sys.executable, args=["-c", STDIO_SERVER])
    async with Client(stdio_client(parameters)) as client:
        assert client.protocol_version == "2026-07-28"
        for _ in range(2):
            assert payload(await client.call_tool("archicad_get_job", {})) == {"jobs": []}
