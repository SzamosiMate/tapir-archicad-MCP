"""Run one read-only SQL query over table rows, in a temporary SQLite database of its own."""

import math
import re
import sqlite3
import statistics
import time
import unicodedata
from collections import Counter
from collections.abc import Callable, Iterator, Mapping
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
from tapir_archicad_mcp.results.storage import Storage, is_full, open_database, stored, too_large
from tapir_archicad_mcp.results.tables import describe_columns, item_builder

# One value is always held in memory as a whole.
MAX_VALUE_BYTES = 10_000_000
PREVIEW_ROWS = 20
PREVIEW_BYTES = 8 * 1024
_PREVIEW_LIST = 10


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
# Quoted text and comments are found too, so that nothing inside them is taken for the real thing.
_NOCASE = re.compile(
    r"""'[^']*'|"[^"]*"|`[^`]*`|\[[^]]*]|--[^\n]*|/\*(?s:.*?)\*/|(\bcollate\s+nocase\b)""", re.IGNORECASE
)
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
    """Rows with a null count as not successful, so a command they are passed to skips and reports them.

    `possible` names the columns a table can have. One that no row has now, but the sql mentions, is null everywhere.
    """
    db = open_database(max_bytes)
    columns: dict[str, list[str]] = {}
    sources: dict[str, int] = {}
    storage = Storage(max_bytes)
    nulls: Counter[str] = Counter()
    first: list = []
    incomplete = 0

    def rows() -> Iterator[tuple[int, bool, None, Any]]:
        nonlocal incomplete
        build = item_builder(names)
        for position, row in enumerate(answer):
            item = build(row)
            complete = None not in row
            if not complete:
                incomplete += 1
                nulls.update(name for name, value in zip(names, row, strict=True) if value is None)
            if len(first) < PREVIEW_ROWS:
                first.append(item)
            yield position, complete, None, item

    try:
        files: dict[Path, str] = {}
        for name, source in tables.items():
            if isinstance(source, DatabaseTable):
                columns[name], sources[name] = attach_table(db, name, source, files)
                continue
            if isinstance(source, FileRows):
                columns[name], sources[name] = fill_table(db, name, source.records, source.columns)
                use_one_kind_of_number(db, name)
                continue
            expected = (possible or {}).get(name, [])
            mentioned = [column for column in expected if _mentions(sql, column)]
            columns[name], sources[name] = fill_table(db, name, source, mentioned)
            if not sources[name]:
                # An error message for an empty table lists what it could have.
                columns[name] = column_names(dict.fromkeys(expected))
        _lock(db, max_seconds)
        names, answer = _fetch(db, sql)
        schema = ListSchema(returned=tuple(name for name in names if name != "error"))
        storage.add_list("rows", rows(), schema, has_inputs=True, own_inputs=True)
    except (sqlite3.Error, OverflowError) as exc:
        if is_full(exc):
            raise too_large(max_bytes) from None
        raise ToolError(_explain(exc, columns, max_seconds)) from None
    finally:
        db.close()

    count = storage.fields["rows"].length
    summary = {
        "kind": "query",
        # Every handle describes what it offers under tables. What the query read is under sources.
        "tables": {"rows": {"rows": count, "columns": describe_columns(column_names(dict.fromkeys(names)))}},
        "sources": sources,
        "rowsWithNull": incomplete,
        "nulls": {name: nulls[name] for name in names if name in nulls},
        "preview": _preview(first),
    }
    return stored(StoredResult({}, summary, schemas={"rows": schema}), storage, ("rows",))


def _mentions(sql: str, column: str) -> bool:
    # The first test is cheap: element details have thousands of columns.
    return column.lower() in sql.lower() and bool(
        re.search(rf"(?<!\w){re.escape(column)}(?![\w.[])", sql, re.IGNORECASE)
    )


def _lock(db: sqlite3.Connection, max_seconds: float) -> None:
    for name, function in FUNCTIONS.items():
        db.create_function(name, 1, function, deterministic=True)
    for name, aggregate in AGGREGATES.items():
        db.create_aggregate(name, 1, aggregate)
    db.create_collation("accents", _collate)
    # Without this, a mistyped column in double quotes is silently read as text.
    db.setconfig(sqlite3.SQLITE_DBCONFIG_DQS_DML, False)
    db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, MAX_VALUE_BYTES)
    deadline = time.monotonic() + max_seconds
    db.set_progress_handler(lambda: time.monotonic() > deadline, 10_000)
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


def _explain(exc: Exception, columns: dict[str, list[str]], max_seconds: float) -> str:
    message = str(exc)
    if message == "interrupted":
        return f"The query was stopped after {max_seconds:g} seconds. Check the join conditions."
    if any(text in message for text in ("not authorized", "authorization denied", "cannot modify")):
        return "Only reading is allowed: write one select statement over the given tables."
    if "no such function" in message:
        message += f". Besides SQLite's own functions there are {', '.join([*FUNCTIONS, *AGGREGATES])}"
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
