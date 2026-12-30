"""Retained results on disk.

Each result has a temporary SQLite database of its own. SQLite keeps a small one in memory, moves a growing one to a
file, and deletes that file when the connection closes, even if the process is killed. The connection closes when
nothing uses the result any more, so a result that expires during a query is still there for it.

A stored list is read item by item and looks like any other sequence to the rest of the code.
"""

import json
import sqlite3
import weakref
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from enum import Enum, auto
from itertools import repeat
from typing import Any

from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ImageContent
from multiconn_archicad.utilities.results.batch_results import BatchResult, BatchSlot

from tapir_archicad_mcp.results.model import GAP, Batch, Gap, ListSchema, StoredResult, is_sequence
from tapir_archicad_mcp.results.records import Columns, item_fields, make_record

_IMAGE = "$image"


def open_database(max_bytes: int, *, shared: bool = False) -> sqlite3.Connection:
    """Create a temporary database for one operation or a retained result shared across workers."""
    # Concurrent readers can interfere when CPython reuses a prepared statement (python/cpython#118172).
    options = {"cached_statements": 0} if shared else {}
    db = sqlite3.connect("", check_same_thread=not shared, isolation_level=None, uri=True, **options)
    db.execute("pragma journal_mode = off")
    (page_size,) = db.execute("pragma page_size").fetchone()
    db.execute(f"pragma max_page_count = {max(1, max_bytes // page_size)}")
    return db


def is_full(exc: Exception) -> bool:
    return getattr(exc, "sqlite_errorcode", None) == sqlite3.SQLITE_FULL


class ResultTooLarge(ToolError):
    pass


def too_large(max_bytes: int) -> ResultTooLarge:
    return ResultTooLarge(
        f"The data does not fit: results may take {max_bytes / 1e6:,.0f} MB, or the disk is full. "
        "Use fewer items or columns at a time."
    )


class InputSource(Enum):
    """Where to recover each position's input when this list is forwarded to another command."""

    NONE = auto()
    COMMAND = auto()  # A positional command stores the sent input alongside its answer.
    QUERY_ROW = auto()  # The query row itself identifies the input, even when it was skipped.

    def record(self, sent: Any, item: Any, schema: ListSchema) -> dict[str, Any]:
        """Column discovery and later SQL reads must see identical field names."""
        if self is InputSource.QUERY_ROW:
            return item_fields(item, schema)
        return make_record(sent, item, schema)


class Storage:
    def __init__(self, max_bytes: int) -> None:
        self._max_bytes = max_bytes
        self._db = open_database(max_bytes, shared=True)
        weakref.finalize(self, self._db.close)
        self._db.execute("create table field (name text primary key, value text)")
        # In the order of the command's own result. A field that is not a list is read when it is needed.
        # No StoredList in here: it refers to this object, and the circle would delay closing the database.
        self.fields: dict[str, _ListInfo | None] = {}
        self._with_images: set[str] = set()

    def add_value(self, name: str, value: Any) -> None:
        self.fields[name] = None
        self._write("insert into field values (?, ?)", [(name, self._encoder(name).encode(value))])

    def add_list(
        self,
        name: str,
        rows: Iterable[tuple[int, bool, Any, Any]],
        schema: ListSchema,
        *,
        input_source: InputSource = InputSource.NONE,
    ) -> None:
        """Store rows of (position, is it a success, the input that was sent, the item), in any order."""
        table = f"list{len(self.fields)}"
        self._db.execute(f"create table {table} (position integer primary key, success, sent text, item text)")
        encode = self._encoder(name).encode
        columns = Columns()
        length = 0

        def encoded() -> Iterator[tuple]:
            nonlocal length
            for position, success, sent, item in rows:
                columns.add(input_source.record(sent, item, schema))
                yield (
                    position,
                    success,
                    None if sent is None else encode(sent),
                    None if isinstance(item, Gap) else encode(item),
                )
                length += 1

        self._write(f"insert into {table} values (?, ?, ?, ?)", encoded())
        self.fields[name] = _ListInfo(table, length, columns, schema, input_source)

    def _write(self, sql: str, rows: Iterable[tuple]) -> None:
        try:
            self._db.execute("begin")
            self._db.executemany(sql, rows)
            self._db.execute("commit")
        except sqlite3.OperationalError as exc:
            if is_full(exc):
                raise too_large(self._max_bytes) from None
            raise

    def _encoder(self, name: str) -> json.JSONEncoder:
        def image(value: Any) -> dict:
            if not isinstance(value, ImageContent):
                raise TypeError(f"Cannot store {type(value).__name__}.")
            self._with_images.add(name)
            return {_IMAGE: value.data, "type": value.mime_type}

        return json.JSONEncoder(separators=(",", ":"), default=image)

    def decode(self, name: str, text: str) -> Any:
        return json.loads(text, object_hook=_image if name in self._with_images else None)

    def read(self, sql: str, *parameters: Any) -> sqlite3.Cursor:
        return self._db.execute(sql, parameters)

    @property
    def size(self) -> int:
        return self.read("select page_count * page_size from pragma_page_count, pragma_page_size").fetchone()[0]


def _image(value: dict) -> Any:
    return ImageContent(type="image", data=value[_IMAGE], mime_type=value["type"]) if _IMAGE in value else value


@dataclass(frozen=True)
class _ListInfo:
    table: str
    length: int
    columns: Columns
    schema: ListSchema
    input_source: InputSource


@dataclass(frozen=True, eq=False)
class StoredList(Sequence):
    _storage: Storage
    _name: str
    _info: _ListInfo

    @property
    def columns(self) -> Columns:
        return self._info.columns

    @property
    def schema(self) -> ListSchema:
        return self._info.schema

    def __len__(self) -> int:
        return self._info.length

    def __getitem__(self, index: int) -> Any:
        row = self._storage.read(f"select item from {self._info.table} where position = ?", index).fetchone()
        if row is None:
            raise IndexError(index)
        return self._item(row[0])

    def __iter__(self) -> Iterator[Any]:
        for (text,) in self._storage.read(f"select item from {self._info.table} order by position"):
            yield self._item(text)

    def records(self) -> Iterator[dict[str, Any]]:
        for _, sent, item in self._rows():
            yield self._info.input_source.record(sent, item, self.schema)

    def batch(self) -> Batch:
        """The outcomes and inputs, loaded for one call. Every item that is not a success counts as failed earlier."""
        rows = list(self._rows())
        slots = tuple(BatchSlot.success(item) if success else BatchSlot.upstream_failed() for success, _, item in rows)
        inputs = None
        if self._info.input_source is InputSource.QUERY_ROW:
            inputs = tuple(item for _, _, item in rows)
        elif self._info.input_source is InputSource.COMMAND:
            inputs = tuple(sent for _, sent, _ in rows)
        return Batch(BatchResult(slots), inputs)

    def _rows(self) -> Iterator[tuple[bool, Any, Any]]:
        for success, sent, item in self._storage.read(
            f"select success, sent, item from {self._info.table} order by position"
        ):
            yield bool(success), None if sent is None else self._storage.decode(self._name, sent), self._item(item)

    def _item(self, text: str | None) -> Any:
        return GAP if text is None else self._storage.decode(self._name, text)


@dataclass(frozen=True, eq=False)
class _Fields(Mapping):
    """The stored result by field name."""

    _storage: Storage

    def __getitem__(self, name: str) -> Any:
        if (info := self._storage.fields[name]) is not None:
            return StoredList(self._storage, name, info)
        (text,) = self._storage.read("select value from field where name = ?", name).fetchone()
        return self._storage.decode(name, text)

    def __contains__(self, name: object) -> bool:
        return name in self._storage.fields

    def __iter__(self) -> Iterator[str]:
        return iter(self._storage.fields)

    def __len__(self) -> int:
        return len(self._storage.fields)


@dataclass(frozen=True, eq=False)
class _Batches(Mapping):
    """The outcome lists by field name."""

    _storage: Storage
    _names: tuple[str, ...]

    def __getitem__(self, name: str) -> Batch:
        if name not in self._names:
            raise KeyError(name)
        return StoredList(self._storage, name, self._storage.fields[name]).batch()

    def __contains__(self, name: object) -> bool:
        # Without this, looking for a name would load the whole list.
        return name in self._names

    def __iter__(self) -> Iterator[str]:
        return iter(self._names)

    def __len__(self) -> int:
        return len(self._names)


def keep(result: StoredResult, max_bytes: int) -> StoredResult:
    """Move a command's result out of memory."""
    storage = Storage(max_bytes)
    for name, value in result.data.items():
        if not is_sequence(value):
            storage.add_value(name, value)
            continue
        schema = result.schemas.get(name) or ListSchema()
        if (batch := result.batches.get(name)) is None:
            storage.add_list(name, ((index, True, None, item) for index, item in enumerate(value)), schema)
        else:
            success = (slot.is_success for slot in batch.outcomes.slots)
            inputs = repeat(None, len(value)) if batch.inputs is None else batch.inputs
            rows = zip(range(len(value)), success, inputs, value, strict=True)
            source = InputSource.NONE if batch.inputs is None else InputSource.COMMAND
            storage.add_list(name, rows, schema, input_source=source)
    return stored(result, storage, tuple(result.batches))


def stored(result: StoredResult, storage: Storage, batches: tuple[str, ...]) -> StoredResult:
    return replace(result, data=_Fields(storage), batches=_Batches(storage, batches), size=storage.size)
