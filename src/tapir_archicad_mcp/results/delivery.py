"""Bounded JSON rendering and the delivery decision for a completed result."""

import asyncio
import json
from collections.abc import Mapping
from contextvars import ContextVar
from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Any

from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult, ImageContent, TextContent

from tapir_archicad_mcp.jobs import Job, JobStatus, JobStore
from tapir_archicad_mcp.results.budget import JSON_ENCODER, ResultBudget
from tapir_archicad_mcp.results.contracts import CommandMetadata, Presentation
from tapir_archicad_mcp.results.model import Gap, StoredResult, is_sequence
from tapir_archicad_mcp.results.references import PreparedCall
from tapir_archicad_mcp.results.tables import describe_tables
from tapir_archicad_mcp.tool_results import build_result


class ResultMode(StrEnum):
    AUTO = "auto"
    INLINE = "inline"
    HANDLE = "handle"


class ByteLimitExceeded(Exception):
    pass


@dataclass(frozen=True)
class Encoded:
    text: str
    images: tuple[ImageContent, ...]

    def mcp(self) -> CallToolResult:
        return CallToolResult(
            content=[TextContent(type="text", text=self.text), *self.images],
            structured_content=json.loads(self.text),
        )


def encode(value: Any, limit: int | None = None, *, max_images: int | None = None) -> Encoded:
    """Stop at the byte limit without materializing unbounded lists or large strings."""
    chunks: list[str] = []
    images: list[ImageContent] = []
    remaining = limit

    def emit(part: str):
        nonlocal remaining
        if remaining is not None:
            remaining -= len(part.encode("utf-8"))
            if remaining < 0:
                raise ByteLimitExceeded
        chunks.append(part)

    def write(item: Any):
        if isinstance(item, Gap):
            write(item.data)
        elif isinstance(item, ImageContent):
            if max_images is not None and len(images) >= max_images:
                raise ByteLimitExceeded
            images.append(item)
            write(f"returned as MCP image content #{len(images)}")
        elif isinstance(item, Mapping):
            emit("{")
            for index, (key, child) in enumerate(item.items()):
                if index:
                    emit(",")
                write(key)
                emit(":")
                write(child)
            emit("}")
        elif is_sequence(item):
            emit("[")
            for index, child in enumerate(item):
                if index:
                    emit(",")
                write(child)
            emit("]")
        else:
            if isinstance(item, str) and remaining is not None and len(item) > remaining:
                raise ByteLimitExceeded
            emit(JSON_ENCODER.encode(item))

    write(value)
    return Encoded("".join(chunks), tuple(images))


@dataclass(frozen=True)
class Completion:
    """A job's retained result together with the delivery decision made when it completed."""

    result: StoredResult
    handle_reason: str | None
    notices: dict

    @property
    def size(self) -> int:
        return self.result.size


def complete(result: StoredResult, call: PreparedCall, mode: ResultMode, budget: ResultBudget) -> Completion:
    """Decide how a result that is stored on disk is delivered."""
    root = result.data
    if mode is ResultMode.HANDLE:
        reason = "requested"
    elif "warning" in result.summary:
        # Only a handle response shows the summary.
        reason = "warning"
    elif call.referenced:
        reason = "references"
    else:
        reason = delivery_reason(root, call.command.metadata, mode, budget)
    notices = {}
    if reason is not None:
        # Shown once, when the data arrives, so the first query can already use the right names.
        result = replace(result, summary={**result.summary, "tables": describe_tables(result)})
        notices = {field: _notice(value) for field, value in root.items() if _is_notice(field, value, result)}
    return Completion(result, reason, notices)


def _is_notice(field: str, value: Any, result: StoredResult) -> bool:
    """Whatever is not a table is shown next to the handle: a status, a count, or a list of warnings."""
    if not is_sequence(value):
        return True
    return field not in result.batches and len(value) > 0 and all(isinstance(item, str) for item in value)


def _notice(value: Any) -> Any:
    try:
        return json.loads(encode(value, 768, max_images=0).text)
    except ByteLimitExceeded:
        pass
    if isinstance(value, str):
        return {"sample": value[:160], "truncated": True}
    if is_sequence(value):
        first = value[0] if value else None
        summary = {"count": len(value), "truncated": True}
        if isinstance(first, str):
            summary["sample"] = first[:160]
        return summary
    if isinstance(value, Mapping) and isinstance(value.get("message"), str):
        return {"sample": value["message"][:160], "truncated": True}
    return {"truncated": True}


def delivery_reason(root: Mapping, metadata: CommandMetadata, mode: ResultMode, budget: ResultBudget) -> str | None:
    if (
        mode is ResultMode.AUTO
        and metadata.presentation is Presentation.HANDLE_PREFERRED
        and (metadata.inline_if_true is None or root.get(metadata.inline_if_true) is not True)
        # With only empty lists, next to a count or an error, there is nothing to hand over.
        and any(is_sequence(value) and value for value in root.values())
    ):
        return "command_preference"
    try:
        encode(root, budget.auto_bytes if mode is ResultMode.AUTO else budget.inline_bytes)
    except ByteLimitExceeded:
        return "byte_limit"
    return None


def deliver(completion: Completion, result_handle: str, *, job_handle: str | None = None) -> CallToolResult:
    envelope = {"status": "completed"}
    if job_handle is not None:
        envelope["jobHandle"] = job_handle
    if completion.handle_reason is None:
        data = completion.result.data
        return encode(data if job_handle is None else {**envelope, "result": data}).mcp()
    return encode(
        {
            **envelope,
            "resultHandle": result_handle,
            "summary": completion.result.summary,
            "deliveryReason": completion.handle_reason,
            **({"notices": completion.notices} if completion.notices else {}),
        },
    ).mcp()


@dataclass
class TaskOffer:
    """Set for a call whose client supports MCP tasks. A job that is still running is put here, to become a task."""

    job: Job | None = None


task_offer: ContextVar[TaskOffer | None] = ContextVar("task_offer", default=None)


async def deliver_job(store: JobStore, job: Job) -> CallToolResult:
    """Wait for a new job up to the threshold, and deliver its result, or else its handle or a task."""
    offer = task_offer.get()
    await store.wait(job, None if offer is None else store.settings.task_threshold_seconds)
    if job.status is JobStatus.RUNNING:
        if offer is not None:
            offer.job = job
        return build_result(
            {
                "status": job.status.value,
                "jobHandle": job.handle,
                "command": job.command,
                **job.progress,
                "next": "Poll with archicad_get_job using this jobHandle.",
            }
        )
    return await asyncio.to_thread(finished_result, job)


def finished_result(job: Job) -> CallToolResult:
    if job.status is JobStatus.FAILED:
        raise ToolError(job.error["message"])
    return deliver(job.result, job.result_handle)
