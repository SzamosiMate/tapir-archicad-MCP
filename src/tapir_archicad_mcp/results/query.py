"""Run one read-only SQL query over table rows, in an in-memory SQLite database of its own."""

import math
import re
import sqlite3
import statistics
import time
import unicodedata
from collections.abc import Callable, Mapping
from typing import Any

from mcp.server.mcpserver.exceptions import ToolError
from multiconn_archicad.utilities.results.batch_results import BatchResult, BatchSlot

from tapir_archicad_mcp.results.delivery import ByteLimitExceeded, encode
from tapir_archicad_mcp.results.model import Batch, ListSchema, StoredResult, is_sequence
from tapir_archicad_mcp.results.tables import column_names, describe_columns, item_builder

MAX_SECONDS = 5
MAX_ROWS = 200_000
MAX_VALUE_BYTES = 10_000_000
MAX_TEXT_CHARS = 100_000_000
PREVIEW_ROWS = 20
PREVIEW_BYTES = 8 * 1024
_PREVIEW_LIST = 10
_GUID = re.compile(r"[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")


# Functions added to SQLite.


def _number(value: Any) -> float | None:
    """Python also reads 1_000 as a number, which would turn an ID into one."""
    try:
        number = float(value) if "_" not in str(value) else math.nan
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _text(function: Callable[[str], str]) -> Callable[[Any], Any]:
    return lambda value: function(value) if isinstance(value, str) else value


def _sort_key(text: str) -> tuple[str, str]:
    """Base letters first, so É sorts next to E instead of after Z."""
    folded = text.casefold()
    return "".join(c for c in unicodedata.normalize("NFKD", folded) if not unicodedata.combining(c)), folded


def _collate(left: str, right: str) -> int:
    a, b = _sort_key(left), _sort_key(right)
    return (a > b) - (a < b)


def _collate_guid(left: str, right: str) -> int:
    """Archicad writes GUIDs in upper or lower case, so the same element can appear both ways."""
    a, b = left.lower(), right.lower()
    return (a > b) - (a < b)


class _Statistic:
    compute: Callable[[list[float]], float]
    minimum = 1

    def __init__(self) -> None:
        self.values: list[float] = []

    def step(self, value: Any) -> None:
        if (number := _number(value)) is not None:
            self.values.append(number)

    def finalize(self) -> float | None:
        return self.compute(self.values) if len(self.values) >= self.minimum else None


class Median(_Statistic):
    compute = staticmethod(statistics.median)


class Stddev(_Statistic):
    compute = staticmethod(statistics.stdev)
    minimum = 2


FUNCTIONS = {"num": _number, "lower": _text(str.lower), "upper": _text(str.upper)}
AGGREGATES = {"median": Median, "stddev": Stddev}
_ALLOWED = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}


# The query.


def run_query(
    tables: dict[str, list[dict[str, Any]]], sql: str, possible: Mapping[str, list[str]] | None = None
) -> StoredResult:
    """Rows with a null count as not successful, so a command they are passed to skips and reports them.

    `possible` names the columns a table can have. One that no row has now, but the sql mentions, is null everywhere.
    """
    db = sqlite3.connect(":memory:")
    db.create_collation("guid", _collate_guid)
    columns: dict[str, list[str]] = {}
    try:
        for name, records in tables.items():
            others = (possible or {}).get(name, [])
            columns[name] = _create_table(db, name, records, [column for column in others if _mentions(sql, column)])
            if not records:
                # An error message then lists what the table could have.
                columns[name] = column_names([dict.fromkeys(others)])
        _lock(db)
        names, rows = _fetch(db, sql)
    except (sqlite3.Error, OverflowError) as exc:
        raise ToolError(_explain(exc, columns)) from None
    finally:
        db.close()

    build = item_builder(names)
    items = tuple(build(row) for row in rows)
    slots = tuple(
        BatchSlot.upstream_failed() if None in row else BatchSlot.success(item)
        for row, item in zip(rows, items, strict=True)
    )
    nulls = {name: count for index, name in enumerate(names) if (count := sum(row[index] is None for row in rows))}
    summary = {
        "kind": "query",
        # Every handle describes what it offers under tables. What the query read is under sources.
        "tables": {"rows": {"rows": len(items), "columns": describe_columns(column_names([dict.fromkeys(names)]))}},
        "sources": {name: len(records) for name, records in tables.items()},
        "rowsWithNull": sum(not slot.is_success for slot in slots),
        "nulls": nulls,
        "preview": _preview(items),
    }
    # The same tuple serves as rows and as inputs, so a row that is not sent can still be identified later.
    schemas = {"rows": ListSchema(returned=tuple(name for name in names if name != "error"))}
    return StoredResult({"rows": items}, summary, {"rows": Batch(BatchResult(slots), items)}, schemas)


def _mentions(sql: str, column: str) -> bool:
    # The first test is cheap: element details have thousands of columns.
    return column.lower() in sql.lower() and bool(
        re.search(rf"(?<!\w){re.escape(column)}(?![\w.[])", sql, re.IGNORECASE)
    )


def _create_table(db: sqlite3.Connection, name: str, records: list[dict[str, Any]], possible: list[str]) -> list[str]:
    records = [{"result.row" if key == "row" else key: value for key, value in record.items()} for record in records]
    present = {key.lower() for record in records for key in record}
    columns = column_names([*records, dict.fromkeys(c for c in possible if c.lower() not in present)])
    definitions = ", ".join(
        '"' + column.replace('"', '""') + '"' + (" collate guid" if _holds_guids(records, column) else "")
        for column in columns
    )
    db.execute(f'create table "{name}" ({definitions})')
    db.executemany(
        f'insert into "{name}" values ({", ".join("?" * len(columns))})',
        ([index, *(record.get(column) for column in columns[1:])] for index, record in enumerate(records)),
    )
    return columns


def _holds_guids(records: list[dict[str, Any]], column: str) -> bool:
    first = next((value for record in records if (value := record.get(column)) is not None), None)
    return isinstance(first, str) and _GUID.fullmatch(first) is not None


def _lock(db: sqlite3.Connection) -> None:
    for name, function in FUNCTIONS.items():
        db.create_function(name, 1, function, deterministic=True)
    for name, aggregate in AGGREGATES.items():
        db.create_aggregate(name, 1, aggregate)
    db.create_collation("NOCASE", _collate)
    # Without this, a mistyped column in double quotes is silently read as text.
    db.setconfig(sqlite3.SQLITE_DBCONFIG_DQS_DML, False)
    db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, MAX_VALUE_BYTES)
    deadline = time.monotonic() + MAX_SECONDS
    db.set_progress_handler(lambda: time.monotonic() > deadline, 10_000)
    # Last: from here on, only reading is possible.
    db.set_authorizer(lambda action, *_: sqlite3.SQLITE_OK if action in _ALLOWED else sqlite3.SQLITE_DENY)


def _fetch(db: sqlite3.Connection, sql: str) -> tuple[list[str], list[tuple]]:
    cursor = db.execute(sql)
    if cursor.description is None:
        raise ToolError("The sql must be one select statement.")
    names = [column[0] for column in cursor.description]
    rows, characters = [], 0
    for row in cursor:
        for name, value in zip(names, row, strict=True):
            if isinstance(value, bytes) or (isinstance(value, float) and not math.isfinite(value)):
                raise ToolError(f"Column {name!r} returned a value that is not text, a finite number or null.")
            characters += len(value) if isinstance(value, str) else 0
        rows.append(row)
        if len(rows) > MAX_ROWS or characters > MAX_TEXT_CHARS:
            raise ToolError(f"The query returns too much data (limit: {MAX_ROWS:,} rows). Check the join, or filter.")
    return names, rows


def _explain(exc: Exception, columns: dict[str, list[str]]) -> str:
    message = str(exc)
    if message == "interrupted":
        return f"The query was stopped after {MAX_SECONDS} seconds. Check the join conditions."
    if "not authorized" in message or "authorization denied" in message:
        return "Only reading is allowed: write one select statement over the given tables."
    if "no such function" in message:
        message += f". Besides SQLite's own functions there are {', '.join([*FUNCTIONS, *AGGREGATES])}"
    listed = "; ".join(f"{name}: {', '.join(describe_columns(names))}" for name, names in columns.items())
    return f"SQL error: {message}. Tables and columns: {listed}."


def _preview(items: tuple) -> list:
    """The first rows, so a small answer needs no second call. Long lists inside them are cut."""
    rows = [_cut_lists(item) for item in items[:PREVIEW_ROWS]]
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
