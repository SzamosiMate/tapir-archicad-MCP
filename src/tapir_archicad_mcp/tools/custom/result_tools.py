"""Direct tools for reading and transforming retained command results."""

import asyncio
import re
from typing import Annotated

from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult, ToolAnnotations
from pydantic import AfterValidator, Field

from tapir_archicad_mcp.app import mcp
from tapir_archicad_mcp.context import job_store_instance
from tapir_archicad_mcp.jobs import JobStore
from tapir_archicad_mcp.results.delivery import Completion
from tapir_archicad_mcp.results.files import FileTable, open_table, save_table
from tapir_archicad_mcp.results.model import StoredResult
from tapir_archicad_mcp.results.query import run_query
from tapir_archicad_mcp.results.reading import read_result
from tapir_archicad_mcp.results.references import Path
from tapir_archicad_mcp.results.sql_functions import SIGNATURES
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
        '{"$handle": resultHandle, "path": ["rows"]}. A command that only reads leaves out columns it does not take and lists '
        "them under ignoredColumns. Any other command refuses them.\n"
        "- tables maps a table name to a retained list. Each item is a row; row is its zero-based position and error "
        "says what failed. Every response with a handle, also from this tool, lists its columns under summary.tables.\n"
        "- Column names describe nesting: `elementId.guid` is the field guid inside elementId, and a name ending in "
        "[] holds a list as JSON, for json_each. Quote them with backticks. The names in the select build the output "
        "items in the same way, so select a list as `holes[]`.\n"
        "- A row starts with the input that was sent, so each result knows its element. A result field with the same "
        "name is called `result.<name>`.\n"
        "- For a property read, or another list with one entry per thing you asked for, give entryNames: your own name "
        "for each entry, in that order. The column `name` then holds the value. A typed read also has "
        "`name.propertyValue.status` and other fields.\n"
        "- Null means no value. A command skips a row containing a null and reports it, so use left join to keep "
        "unmatched rows visible, and do not select error, which is null on a good row.\n"
        '- A table can also be a file on this computer: {"file": "C:/…/rooms.xlsx", "table": "Sheet1"}, also .db or .csv. '
        "The first row holds the column names, an empty cell is null, and dates are text such as 2026-12-24.\n"
        "- A join on a value that is not unique repeats rows. Before a write, check that no target appears twice.\n"
        "- Property values are text, rounded for display. To calculate, read them with "
        "properties_get_typed_property_values_of_elements. To copy them, read with "
        "useSIUnits: true and write the text back unchanged. Write a calculated value as cast(x as text).\n"
        f"- Extra functions: {', '.join(SIGNATURES)}. lower, upper and collate nocase also handle accented letters. "
        "GUID columns match in upper or lower case without them. regexp_extract returns the first group, or the whole "
        "match if there is none.\n"
        "- outline makes a shape from the lists of an element: `details.polygonOutline[]`, `details.polygonArcs[]` and "
        "`details.holes[]`, for fills `details.coordinates[]`, `details.arcs[]` and `details.holes[]`. "
        "A shape is a JSON list of pieces, each with polygonOutline, polygonArcs and holes, as commands accept them. "
        "No shape, such as an empty overlap, is null. Lengths are in metres. st_union merges the shapes of a group. "
        "st_difference with null cuts nothing.\n"
        "Example: copy the fire rating of each zone to the walls with the same apartment. Both were read with "
        "resultMode 'handle' for the two properties apartment and fire rating.\n"
        'tables: {"walls": {"$handle": "result:…", "entryNames": ["apartment", "fire"]}, '
        '"zones": {"$handle": "result:…", "entryNames": ["apartment", "fire"]}}\n'
        "sql: select w.`elementId.guid`, '<fire rating GUID>' as `propertyId.guid`, z.fire as `propertyValue.value` "
        "from walls w left join zones z on z.apartment = w.apartment\n"
        "Then archicad_call_tool with properties_set_property_values_of_elements and params "
        '{"elementPropertyValues": {"$handle": "<resultHandle of the query>", "path": ["rows"]}}'
    ),
    annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False),
)
async def result_transform(
    tables: Annotated[dict[TableName, Table | FileTable], Field(min_length=1, max_length=16)], sql: str
) -> Annotated[CallToolResult, dict]:
    store = job_store_instance.get()
    # Look the results up now, so they cannot expire before the query runs.
    results = {
        name: store.get_result(table.handle).result for name, table in tables.items() if isinstance(table, Table)
    }
    if len(results) < len(tables):
        _check_files_allowed(store)

    def execute(_handle: str) -> Completion:
        sources, possible = {}, {}
        for name, table in tables.items():
            if isinstance(table, FileTable):
                sources[name] = open_table(table)
            else:
                sources[name], possible[name] = table_rows(name, table, results[name])
        limits = store.settings
        result = run_query(
            sources, sql, possible, max_seconds=limits.max_query_seconds, max_bytes=limits.max_result_bytes
        )
        return Completion(result, "query", {})

    return await deliver_job(store, store.submit("result_transform", None, {"sql": sql}, execute))


@mcp.tool(
    name="result_save",
    title="Save a Retained Result to a File",
    description=(
        "Save one table of a retained result to a file on this computer, without contacting Archicad. The table is "
        "given as in result_transform, which can also read the file again: a table there can be "
        '{"file": "C:/…/rooms.xlsx"} instead of a handle.\n'
        "- .xlsx is for a person who wants to see or edit the table in Excel. A formula has a value only after the "
        "file was saved in Excel.\n"
        "- .db (SQLite) is for large or lasting data. It holds several tables, and is queried without loading it.\n"
        "- .csv is for other programs. All its values are read back as text.\n"
        "The column names are written as they are, so a query can select them again for a command. To choose or "
        "rename columns, use result_transform first. An existing file, or table of a .db file, is only replaced "
        "with overwrite: true. Set it only if the user agreed to replace it."
    ),
    annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True, idempotentHint=True, openWorldHint=False),
)
async def result_save(table: Table, to: FileTable, overwrite: bool = False) -> Annotated[CallToolResult, dict]:
    store = job_store_instance.get()
    _check_files_allowed(store)
    result = store.get_result(table.handle).result

    def execute(_handle: str) -> Completion:
        records, _ = table_rows("table", table, result)
        saved = save_table(records, to, overwrite=overwrite, max_bytes=store.settings.max_result_bytes)
        return Completion(StoredResult(saved, {"kind": "saved"}), None, {})

    return await deliver_job(store, store.submit("result_save", None, {"file": to.file}, execute))


def _check_files_allowed(store: JobStore) -> None:
    if not store.settings.allow_files:
        raise ToolError(
            "This server runs over HTTP, so it cannot read or write files: they would be on the server's computer. "
            "Files work with a server that the client starts itself (stdio)."
        )
