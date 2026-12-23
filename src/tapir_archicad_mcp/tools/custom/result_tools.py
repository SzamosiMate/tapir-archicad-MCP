"""Direct tools for reading retained command results."""

import asyncio
from typing import Annotated

from mcp.types import CallToolResult, ToolAnnotations
from pydantic import Field

from tapir_archicad_mcp.app import mcp
from tapir_archicad_mcp.context import job_store_instance
from tapir_archicad_mcp.results.reading import read_result
from tapir_archicad_mcp.results.references import Path


@mcp.tool(
    name="result_read",
    title="Read Retained Archicad Result",
    description=(
        "Read stored data from a resultHandle as it is, without contacting Archicad. The path holds field names and "
        "zero-based indices; omit it for the whole result. A list is read entry by entry, each with its own path. "
        'A position that was never sent to Archicad reads as {"skipped": ...}. If truncated, repeat with the same '
        "path and the continuation. Large text entries include character offsets."
    ),
    annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False),
)
async def result_read(
    resultHandle: str,
    path: Path | None = None,
    maxEntries: Annotated[int, Field(ge=1, le=100)] = 25,
    continuation: Annotated[str | None, Field(max_length=110)] = None,
) -> Annotated[CallToolResult, dict]:
    return await asyncio.to_thread(
        read_result, job_store_instance.get(), resultHandle, path or [], maxEntries, continuation
    )
