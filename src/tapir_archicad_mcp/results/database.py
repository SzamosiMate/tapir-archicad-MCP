"""The tables of one query or one saved file, in a temporary SQLite database."""

import re
import sqlite3
import time
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from itertools import batched
from pathlib import Path
from typing import Any
from urllib.parse import quote as quote_url

from tapir_archicad_mcp.results.records import column_names

_ROWS_AT_ONCE = 1000
# The names of the filled tables and their row numbers end in $, which no table name of the agent does.
_POSITION = '"row$"'
_GUID = re.compile(r"[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")


@dataclass(frozen=True)
class DatabaseTable:
    """A table in a SQLite file. It is read where it is, not copied."""

    path: Path
    name: str


@dataclass(frozen=True)
class FileRows:
    """The rows of an Excel sheet or a CSV file. The columns are known even if there is no row."""

    columns: list[str]
    records: Iterable[dict[str, Any]]


class TimeIsUp(Exception):
    pass


def until[Row](deadline: float, rows: Iterable[Row]) -> Iterator[Row]:
    """SQLite only watches the time while it works itself, not while it is given rows."""
    for row in rows:
        if time.monotonic() > deadline:
            raise TimeIsUp
        yield row


def quote(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def read_only(path: Path) -> str:
    """The address that opens a SQLite file without a way to change it."""
    text = path.as_posix()
    return f"file://{'' if text.startswith('/') else '/'}{quote_url(text)}?mode=ro"


def _guid_rule(value: Any) -> str:
    """Archicad writes GUIDs in upper or lower case, so the same element can appear both ways."""
    return " collate nocase" if isinstance(value, str) and _GUID.fullmatch(value) else ""


def guid_rule(db: sqlite3.Connection, source: str, field: str) -> str:
    column = quote(field)
    first = db.execute(f"select {column} from {source} where {column} is not null limit 1").fetchone()
    return _guid_rule(first and first[0])


def fill_table(
    db: sqlite3.Connection, name: str, records: Iterable[dict[str, Any]], possible: Iterable[str] = ()
) -> tuple[list[str], int]:
    """Fill a table in one pass. A column is added at its first value, which shows whether it holds GUIDs."""
    source = quote(f"{name}$")
    db.execute(f"create table {source} ({_POSITION} integer primary key)")
    # Every field in order of appearance, and the ones among them that have a value.
    seen: dict[str, None] = {}
    filled: dict[str, None] = {}
    count = 0
    for chunk in batched(records, _ROWS_AT_ONCE):
        for record in chunk:
            for field, value in record.items():
                if value is not None and field not in filled:
                    db.execute(f"alter table {source} add column {quote(field)}{_guid_rule(value)}")
                    filled[field] = None
            seen |= dict.fromkeys(record)
        fields = list(filled)
        db.execute("begin")
        db.executemany(
            f"insert into {source} ({_POSITION}{''.join(f', {quote(field)}' for field in fields)}) "
            f"values (?{', ?' * len(fields)})",
            ([index, *map(record.get, fields)] for index, record in enumerate(chunk, count)),
        )
        db.execute("commit")
        count += len(chunk)

    seen |= dict.fromkeys(column for column in possible if not _exists(column, seen))
    values = {field: quote(field) if field in filled else "null" for field in seen}
    return _add_view(db, name, source, _POSITION, values), count


def use_one_kind_of_number(db: sqlite3.Connection, name: str) -> None:
    """Excel does not tell 3 from 3.0. In a column with fractions, a 3 is one too, or 3 / 2 would be 1 in SQL."""
    source = quote(f"{name}$")
    for _, column, *_ in db.execute(f"pragma table_info({source})").fetchall()[1:]:
        column = quote(column)
        if db.execute(f"select 1 from {source} where typeof({column}) = 'real' limit 1").fetchone():
            db.execute(f"update {source} set {column} = {column} * 1.0 where typeof({column}) = 'integer'")


def _ignores_case(db: sqlite3.Connection, source: str, field: str) -> bool:
    column = quote(field)
    test = f"select {column} = upper({column}) and {column} = lower({column}) from {source} where {column} is not null"
    return bool(db.execute(f"{test} limit 1").fetchone()[0])


def attach_table(
    db: sqlite3.Connection, name: str, table: DatabaseTable, files: dict[Path, str]
) -> tuple[list[str], int]:
    """Make a table of a SQLite file available for reading. `files` holds the names of the files attached so far."""
    if table.path not in files:
        db.execute("attach ? as ?", (read_only(table.path), f"file{len(files)}"))
        files[table.path] = f"file{len(files)}"
    source = f"{files[table.path]}.{quote(table.name)}"
    fields = [column[0] for column in db.execute(f"select * from {source} limit 0").description]
    values = {}
    for field in fields:
        rule = guid_rule(db, source, field)
        # Files saved here have the rule already. As part of the view it works too, but large left joins are slow.
        values[field] = quote(field) + ("" if rule and _ignores_case(db, source, field) else rule)
    try:
        # Files saved here number the rows without gaps. Others have to be counted, which is slower.
        dense = f"select min(rowid) = 1 and max(rowid) = count(*) from {source}"
        position = "rowid - 1" if db.execute(dense).fetchone()[0] else "row_number() over (order by rowid) - 1"
    except sqlite3.Error:
        # A view, for example, has no row numbers.
        position = "null"
    (count,) = db.execute(f"select count(*) from {source}").fetchone()
    return _add_view(db, name, source, position, values), count


def _add_view(db: sqlite3.Connection, name: str, source: str, position: str, values: Mapping[str, str]) -> list[str]:
    """The table as a query sees it: the columns in order, with the row number first and the error last."""
    columns = column_names(values)
    expressions = [
        position,
        *(value for field, value in values.items() if field != "error"),
        values.get("error", "null"),
    ]
    listed = ", ".join(f"{value} as {quote(column)}" for value, column in zip(expressions, columns, strict=True))
    # Only a temporary view can read a table of another file.
    db.execute(f"create temp view {quote(name)} as select {listed} from {source}")
    return columns


def _exists(column: str, seen: Iterable[str]) -> bool:
    """As a column, or as the parent of others."""
    return any(f"{field}.".lower().startswith(f"{column}.".lower()) for field in seen)
