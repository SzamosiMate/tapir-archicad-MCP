"""MCP tasks: a client that supports them follows a slow job itself, so its agent does not have to poll.

https://github.com/modelcontextprotocol/ext-tasks/blob/main/specification/2026-07-28/tasks.md
"""

import asyncio
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from mcp import MCPError
from mcp.server.context import CallNext, HandlerResult, ServerRequestContext
from mcp.server.extension import Extension, MethodBinding
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.mcpserver.server import require_client_extension
from mcp.types import INVALID_PARAMS, CallToolRequestParams, CallToolResult, RequestParams, TextContent
from mcp_types.version import MODERN_PROTOCOL_VERSIONS

from tapir_archicad_mcp.context import job_store_instance
from tapir_archicad_mcp.jobs import Job, JobSettings, JobStatus
from tapir_archicad_mcp.results.delivery import TaskOffer, finished_result, task_offer

# A task was already running for some seconds when it was created. Most end soon after; the others are not urgent.
POLL_INTERVAL_MS = 2_000
LONG_POLL_INTERVAL_MS = 10_000
LONG_AFTER_SECONDS = 60


class TaskParams(RequestParams):
    task_id: str


class TasksExtension(Extension):
    """Offers the jobs of the job store as MCP tasks. The id of a task is the handle of its job."""

    identifier = "io.modelcontextprotocol/tasks"

    def methods(self) -> Sequence[MethodBinding]:
        versions = frozenset(MODERN_PROTOCOL_VERSIONS)
        return [
            MethodBinding("tasks/get", TaskParams, self._get, versions),
            MethodBinding("tasks/update", TaskParams, self._acknowledge, versions),
            MethodBinding("tasks/cancel", TaskParams, self._acknowledge, versions),
        ]

    async def intercept_tool_call(
        self, params: CallToolRequestParams, ctx: ServerRequestContext[Any, Any], call_next: CallNext
    ) -> HandlerResult:
        # The client decides this for each call.
        if not self._supported(ctx):
            return await call_next(ctx)
        offer = TaskOffer()
        token = task_offer.set(offer)
        try:
            result = await call_next(ctx)
        finally:
            task_offer.reset(token)
        if offer.job is None:
            return result
        return {"resultType": "task", **_task(offer.job, job_store_instance.get().settings, JobStatus.RUNNING)}

    def _supported(self, ctx: ServerRequestContext[Any, Any]) -> bool:
        capabilities = ctx.session.client_capabilities
        return (
            # An older connection cannot carry a task as the answer to a call.
            ctx.protocol_version in MODERN_PROTOCOL_VERSIONS
            and capabilities is not None
            and self.identifier in (capabilities.extensions or {})
        )

    async def _get(self, ctx: ServerRequestContext[Any, Any], params: TaskParams) -> dict[str, Any]:
        job = self._job(ctx, params)
        # Read once, because the job can end at any moment.
        status = job.status
        task = _task(job, job_store_instance.get().settings, status)
        if status is not JobStatus.RUNNING:
            result = await asyncio.to_thread(_call_result, job)
            task["result"] = result.model_dump(by_alias=True, mode="json", exclude_none=True)
        return task

    async def _acknowledge(self, ctx: ServerRequestContext[Any, Any], params: TaskParams) -> dict[str, Any]:
        """Neither changes the job: no task asks for input, and a command cannot be taken back from Archicad."""
        self._job(ctx, params)
        return {}

    def _job(self, ctx: ServerRequestContext[Any, Any], params: TaskParams) -> Job:
        require_client_extension(ctx, self.identifier)
        try:
            return job_store_instance.get().get(params.task_id)
        except ToolError:
            raise MCPError(code=INVALID_PARAMS, message="Unknown or expired task.") from None


def _call_result(job: Job) -> CallToolResult:
    """What the call would have returned. A failed command is a result too, not a failed task."""
    try:
        return finished_result(job)
    except ToolError as exc:
        return CallToolResult(content=[TextContent(type="text", text=str(exc))], is_error=True)


def _task(job: Job, settings: JobSettings, status: JobStatus) -> dict[str, Any]:
    created = datetime.fromisoformat(job.submitted_at)
    task: dict[str, Any] = {"taskId": job.handle, "createdAt": job.submitted_at, "lastUpdatedAt": job.updated_at}
    if status is not JobStatus.RUNNING:
        # The lifetime of a job starts when it ends, that of a task when it is created.
        age = datetime.fromisoformat(job.completed_at) - created
        ttl = settings.job_ttl_seconds
        return {**task, "status": "completed", "ttlMs": round((age.total_seconds() + ttl) * 1000) if ttl else None}
    long = (datetime.now(UTC) - created).total_seconds() >= LONG_AFTER_SECONDS
    return {
        **task,
        "status": "working",
        "statusMessage": _message(job),
        # A running job is never removed.
        "ttlMs": None,
        "pollIntervalMs": LONG_POLL_INTERVAL_MS if long else POLL_INTERVAL_MS,
    }


def _message(job: Job) -> str:
    if progress := job.progress.get("progress"):
        return f"{job.command}: {progress['itemsDone']} of {progress['itemsTotal']} items done"
    return f"{job.command} is running"
