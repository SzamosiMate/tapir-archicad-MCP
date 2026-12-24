"""Direct tools for reading and transforming retained command results."""

import asyncio
import re
from typing import Annotated

from mcp.types import CallToolResult, ToolAnnotations
from pydantic import AfterValidator, Field

from tapir_archicad_mcp.app import mcp
from tapir_archicad_mcp.context import job_store_instance
from tapir_archicad_mcp.results.delivery import Completion
from tapir_archicad_mcp.results.query import AGGREGATES, FUNCTIONS, run_query
from tapir_archicad_mcp.results.reading import read_result
from tapir_archicad_mcp.results.references import Path
from tapir_archicad_mcp.results.tables import Table, table_rows
from tapir_archicad_mcp.tools.custom.functions import deliver_job


def _table_name(name: str) -> str:
    if not re.fullmatch(r"[A-Za-z]\w{0,63}", name, re.ASCII):
        raise ValueError("Use letters, digits and underscores for a table name, starting with a letter.")
    return name


# Checked here rather than in the schema, where a key pattern is not supported by every client.
TableName = Annotated[str, AfterValidator(_table_name)]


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


@mcp.tool(
    name="result_transform",
    title="Transform Retained Results With SQL",
    description=(
        "Filter, join, reshape, count or total retained results with one SQLite select statement, without contacting "
        "Archicad. Returns a new resultHandle and the first rows. Pass its rows to a command with "
        '{"$handle": resultHandle, "path": ["rows"]}.\n'
        "- tables maps a table name to a retained list. Each item is a row; row is its zero-based position and error "
        "says what failed. Every response with a handle, also from this tool, lists its columns under summary.tables.\n"
        "- Column names describe nesting: `elementId.guid` is the field guid inside elementId, and a name ending in "
        "[] holds a list as JSON, for json_each. Quote them with backticks. The names in the select build the output "
        "items in the same way.\n"
        "- A row starts with the input that was sent, so each result knows its element. A result field with the same "
        "name is called `result.<name>`.\n"
        "- For a property read, or another list with one entry per thing you asked for, give columns: your own name "
        "for each entry, in that order. They replace the column ending in [].\n"
        "- Null means no value. A command skips a row containing a null and reports it, so use left join to keep "
        "unmatched rows visible. Select only the fields the command needs, because error is null on a good row.\n"
        "- A join on a value that is not unique repeats rows. Before a write, check that no target appears twice.\n"
        "- Property values are text, rounded for display. To calculate, read them with "
        "properties_get_typed_property_values_of_elements and use `name.propertyValue.value`. To copy them, read "
        "with useSIUnits: true and write the text back unchanged. Write a calculated value as cast(x as text).\n"
        f"- Extra functions: {', '.join(f'{name}(x)' for name in [*FUNCTIONS, *AGGREGATES])}. lower, upper and "
        "collate nocase also handle accented letters. GUID columns match in upper or lower case without them.\n"
        "Example: copy the fire rating of each zone to the walls with the same apartment. Both were read with "
        "resultMode 'handle' for the two properties apartment and fire rating.\n"
        'tables: {"walls": {"$handle": "result:…", "columns": ["apartment", "fire"]}, '
        '"zones": {"$handle": "result:…", "columns": ["apartment", "fire"]}}\n'
        "sql: select w.`elementId.guid`, '<fire rating GUID>' as `propertyId.guid`, z.fire as `propertyValue.value` "
        "from walls w left join zones z on z.apartment = w.apartment\n"
        "Then archicad_call_tool with properties_set_property_values_of_elements and params "
        '{"elementPropertyValues": {"$handle": "<resultHandle of the query>", "path": ["rows"]}}'
    ),
    annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False),
)
async def result_transform(
    tables: Annotated[dict[TableName, Table], Field(min_length=1, max_length=16)], sql: str
) -> Annotated[CallToolResult, dict]:
    store = job_store_instance.get()
    # Look the results up now, so they cannot expire before the query runs.
    sources = {name: (table, store.get_result(table.handle).result) for name, table in tables.items()}

    def execute(_handle: str) -> Completion:
        loaded = {name: table_rows(name, table, result) for name, (table, result) in sources.items()}
        rows = {name: records for name, (records, _) in loaded.items()}
        possible = {name: columns for name, (_, columns) in loaded.items()}
        limits = store.settings
        result = run_query(rows, sql, possible, max_seconds=limits.max_query_seconds, max_bytes=limits.max_result_bytes)
        return Completion(result, "query", {})

    return await deliver_job(store, store.submit("result_transform", None, {"sql": sql}, execute))
