"""Run one read-only SQL query over table rows, in a temporary SQLite database of its own."""

import json
import math
import re
import sqlite3
import time
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

from mcp.server.mcpserver.exceptions import ToolError

from tapir_archicad_mcp.results.database import (
    DatabaseTable,
    FileRows,
    Source,
    attach_table,
    fill_table,
    use_one_kind_of_number,
)
from tapir_archicad_mcp.results.delivery import ByteLimitExceeded, encode
from tapir_archicad_mcp.results.model import ListSchema, StoredResult, is_sequence
from tapir_archicad_mcp.results.records import column_names
from tapir_archicad_mcp.results.sql_functions import SIGNATURES, add_functions, collate_accents
from tapir_archicad_mcp.results.storage import InputSource, Storage, is_full, open_database, stored, too_large
from tapir_archicad_mcp.results.tables import describe_columns, item_builder

# One value is always held in memory as a whole.
MAX_VALUE_BYTES = 10_000_000
PREVIEW_ROWS = 20
PREVIEW_BYTES = 8 * 1024
_PREVIEW_LIST = 10


# Quoted text and comments are found too, so that nothing inside them is taken for the real thing.
_NOCASE = re.compile(
    r"""'[^']*'|"[^"]*"|`[^`]*`|\[[^]]*]|--[^\n]*|/\*(?s:.*?)\*/|(\bcollate\s+nocase\b)""", re.IGNORECASE
)
_ORDERED_SUBQUERY = re.compile(r"\(\s*select\b.*\border\s+by\b", re.IGNORECASE | re.DOTALL)
_ALLOWED = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}


# The query.


def run_query(
    tables: Mapping[str, Source],
    sql: str,
    possible: Mapping[str, list[str]] | None = None,
    *,
    max_seconds: float = 60,
    max_bytes: int = 4 * 1024**3,
) -> StoredResult:
    """Rows with a null, also inside a list, count as not successful. A command they are passed to skips and reports
    them.

    `possible` names the columns a table can have. One that no row has now, but the sql mentions, is null everywhere.
    """
    deadline = time.monotonic() + max_seconds
    db = open_database(max_bytes)
    db.set_progress_handler(lambda: time.monotonic() > deadline, 10_000)
    columns: dict[str, list[str]] = {}
    sources: dict[str, int] = {}
    storage = Storage(max_bytes)
    nulls: Counter[str] = Counter()
    first: list = []
    failures: list[str] = []
    incomplete = 0

    def rows(names: list[str], answer: Iterator[tuple]) -> Iterator[tuple[int, bool, None, Any]]:
        nonlocal incomplete
        build = item_builder(names)
        for position, row in enumerate(answer):
            item = build(row)
            missing = [name for name, value in zip(names, row, strict=True) if _has_null(name, value)]
            if missing:
                incomplete += 1
                nulls.update(missing)
            if len(first) < PREVIEW_ROWS:
                first.append(item)
            yield position, not missing, None, item

    try:
        files: dict[Path, str] = {}
        for name, source in tables.items():
            expected = (possible or {}).get(name, [])
            columns[name], sources[name] = _load_table(db, name, _until(deadline, source), files, sql, expected)

        _restrict_query(db, deadline, failures)
        names, answer = _fetch(db, sql)
        schema = ListSchema(returned=tuple(name for name in names if name != "error"))
        storage.add_list("rows", rows(names, answer), schema, input_source=InputSource.QUERY_ROW)
    except (sqlite3.Error, OverflowError) as exc:
        if is_full(exc):
            raise too_large(max_bytes) from None
        message = failures[0] if failures else str(exc)
        if message == "interrupted" and (loading := [name for name in tables if name not in columns]):
            message = f"Loading table {loading[0]!r} took longer than the {max_seconds:g} seconds a query may take."
            raise ToolError(f"{message} Use a smaller table, or start the server with --query-max-seconds.") from None
        raise ToolError(_explain(message, sql, columns, max_seconds)) from None
    finally:
        db.close()

    count = storage.fields["rows"].length
    preview = _preview(first)
    summary = {
        "kind": "query",
        # Every handle describes what it offers under tables. What the query read is under sources.
        "tables": {"rows": {"rows": count, "columns": describe_columns(column_names(dict.fromkeys(names)))}},
        "sources": sources,
        "rowsWithNull": incomplete,
        "nulls": {name: nulls[name] for name in names if name in nulls},
        "preview": preview,
    }
    if hidden := count - len(preview):
        summary["rowsNotInPreview"] = hidden
    return stored(StoredResult({}, summary, schemas={"rows": schema}), storage, ("rows",))


def _has_null(name: str, value: Any) -> bool:
    if value is None:
        return True
    # The text is only parsed again if it can hold a null.
    return name.endswith("[]") and "null" in value and _contains_null(json.loads(value))


def _contains_null(value: Any) -> bool:
    if isinstance(value, (list, dict)):
        return any(map(_contains_null, value.values() if isinstance(value, dict) else value))
    return value is None


def _load_table(
    db: sqlite3.Connection, name: str, source: Source, files: dict[Path, str], sql: str, expected: list[str]
) -> tuple[list[str], int]:
    """Prepare a query source and return its column names for diagnostics and its row count."""
    if isinstance(source, DatabaseTable):
        return attach_table(db, name, source, files)
    if isinstance(source, FileRows):
        columns, count = fill_table(db, name, source.records, source.columns)
        use_one_kind_of_number(db, name)
        return columns, count

    mentioned = [column for column in expected if _mentions(sql, column)]
    columns, count = fill_table(db, name, source, mentioned)
    if not count:
        # Even when no rows matched, a SQL error should list the available fields.
        columns = column_names(dict.fromkeys(expected))
    return columns, count


def _until(deadline: float, source: Source) -> Source:
    """SQLite only watches the time while it works itself, not while it is given rows."""

    def watched(records: Iterable[dict[str, Any]]) -> Iterator[dict[str, Any]]:
        for record in records:
            if time.monotonic() > deadline:
                raise sqlite3.OperationalError("interrupted")
            yield record

    if isinstance(source, DatabaseTable):
        return source
    return replace(source, records=watched(source.records)) if isinstance(source, FileRows) else watched(source)


def _mentions(sql: str, column: str) -> bool:
    # The first test is cheap: element details have thousands of columns.
    return column.lower() in sql.lower() and bool(
        re.search(rf"(?<!\w){re.escape(column)}(?![\w.[])", sql, re.IGNORECASE)
    )


def _restrict_query(db: sqlite3.Connection, deadline: float, failures: list[str]) -> None:
    add_functions(db, deadline, failures)
    db.create_collation("accents", collate_accents)
    # Without this, a mistyped column in double quotes is silently read as text.
    db.setconfig(sqlite3.SQLITE_DBCONFIG_DQS_DML, False)
    db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, MAX_VALUE_BYTES)
    # Last: from here on, only reading is possible.
    db.set_authorizer(lambda action, *_: sqlite3.SQLITE_OK if action in _ALLOWED else sqlite3.SQLITE_DENY)


def _fetch(db: sqlite3.Connection, sql: str) -> tuple[list[str], Iterator[tuple]]:
    # SQLite's own nocase only knows A to Z. It is still needed for GUIDs, where a Python function would be too slow.
    cursor = db.execute(_NOCASE.sub(lambda found: "collate accents" if found[1] else found[0], sql))
    if cursor.description is None:
        raise ToolError("The sql must be one select statement.")
    names = [column[0] for column in cursor.description]

    def rows() -> Iterator[tuple]:
        for row in cursor:
            for name, value in zip(names, row, strict=True):
                if isinstance(value, bytes) or (isinstance(value, float) and not math.isfinite(value)):
                    raise ToolError(f"Column {name!r} returned a value that is not text, a finite number or null.")
            yield row

    return names, rows()


def _explain(message: str, sql: str, columns: dict[str, list[str]], max_seconds: float) -> str:
    if message == "interrupted":
        return f"The query was stopped after {max_seconds:g} seconds. Check the join conditions."
    if any(text in message for text in ("not authorized", "authorization denied", "cannot modify")):
        return "Only reading is allowed: write one select statement over the given tables."
    if "no such function" in message:
        message += f". Besides SQLite's own functions there are {', '.join(SIGNATURES)}"
    if "no such column" in message and _ORDERED_SUBQUERY.search(sql):
        message += (
            ". If it is a column of the outer query: SQLite cannot use one in the order by of a subquery. Join the "
            "tables and group by the outer row instead. With a single min(x) or max(x), the other columns come from "
            "the row that has it"
        )
    listed = "; ".join(f"{name}: {', '.join(describe_columns(names))}" for name, names in columns.items())
    return f"SQL error: {message}. Tables and columns: {listed}."


def _preview(items: list) -> list:
    """The first rows, so a small answer needs no second call. Long lists inside them are cut."""
    rows = [_cut_lists(item) for item in items]
    count = len(rows)
    while count:
        try:
            encode(rows[:count], PREVIEW_BYTES)
        except ByteLimitExceeded:
            count //= 2
        else:
            break
    return rows[:count]


def _cut_lists(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _cut_lists(child) for key, child in value.items()}
    if not is_sequence(value):
        return value
    if len(value) <= _PREVIEW_LIST:
        return [_cut_lists(child) for child in value]
    return [*(_cut_lists(child) for child in value[:3]), f"… {len(value) - 3} more"]
