"""Bounded JSON rendering and the delivery decision for a completed result."""

import json
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from mcp.types import CallToolResult, ImageContent, TextContent

from tapir_archicad_mcp.results.budget import JSON_ENCODER, ResultBudget
from tapir_archicad_mcp.results.contracts import CommandMetadata, Presentation
from tapir_archicad_mcp.results.model import Gap, StoredResult, is_sequence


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


def complete(
    result: StoredResult, metadata: CommandMetadata, mode: ResultMode, budget: ResultBudget, *, referenced: bool = False
) -> Completion:
    root = result.data
    reason = (
        "references" if referenced and mode is not ResultMode.HANDLE else delivery_reason(root, metadata, mode, budget)
    )
    notices = {}
    if reason is not None:
        for field in metadata.summary_fields:
            if field in root:
                try:
                    notices[field] = json.loads(encode(root[field], 768).text)
                except ByteLimitExceeded:
                    notices[field] = _notice_sample(root[field])
    return Completion(result, reason, notices)


def _notice_sample(value: Any) -> dict:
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
    if mode is ResultMode.HANDLE:
        return "requested"
    if (
        mode is ResultMode.AUTO
        and metadata.presentation is Presentation.HANDLE_PREFERRED
        and (metadata.inline_if_true is None or root.get(metadata.inline_if_true) is not True)
        # A count-only variant of an identifier query has no list to hand over.
        and (metadata.count_field is None or is_sequence(root.get(metadata.count_field)))
    ):
        return "command_preference"
    try:
        encode(root, budget.auto_bytes if mode is ResultMode.AUTO else budget.inline_bytes)
    except ByteLimitExceeded:
        return "byte_limit"
    return None


_NEXT_COMMAND = (
    'Pass {"$handle": resultHandle, "path": [...]} in place of any params value that should have the shape of the '
    "selected data, reshape it with result_transform, or inspect it with result_read. archicad_get_command_schema "
    "with include_output shows this result's shape."
)
_NEXT_QUERY = (
    'Pass {"$handle": resultHandle, "path": ["rows"]} in place of a list in params; rows with a null are skipped and '
    'reported. Read more rows with result_read and the path ["rows"].'
)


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
            "next": _NEXT_QUERY if completion.result.summary["kind"] == "query" else _NEXT_COMMAND,
        },
    ).mcp()
