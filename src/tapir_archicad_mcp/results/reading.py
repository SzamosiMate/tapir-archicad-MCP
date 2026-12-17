"""Inspect bounded pieces of a retained result without dispatching a command."""

import hashlib
from collections.abc import Iterator, Mapping, Sequence
from itertools import chain, islice
from typing import Annotated, Any, Literal

from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult
from pydantic import BaseModel, ConfigDict, Field, model_validator

from tapir_archicad_mcp.jobs import JobStore
from tapir_archicad_mcp.results.delivery import ByteLimitExceeded, encode
from tapir_archicad_mcp.results.model import StoredResult, is_sequence
from tapir_archicad_mcp.results.references import Index, Path, select

_MAX_READ_IMAGES = 8


class IndexRange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    start: Index = 0
    stop: Index | None = Field(None, description="Exclusive stop. Omit to read through the end.")

    @model_validator(mode="after")
    def check_order(self):
        if self.stop is not None and self.stop < self.start:
            raise ValueError("Range stop must be at or after start.")
        return self


Indices = Annotated[list[Index], Field(max_length=256)] | IndexRange


class ReadSelection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    paths: list[Path] = Field(default_factory=lambda: [[]], min_length=1, max_length=16)
    indices: Indices | None = Field(None, description="Indices or range on each selected list or outcome list.")
    view: Literal["data", "successes", "errors", "inputs"] = Field(
        "data",
        description=(
            "data reads the stored values. successes and errors filter an outcome list; "
            "inputs reads the originating inputs of a positional result."
        ),
    )


def _indices(selection: Indices | None, length: int, label: str) -> Sequence[int]:
    if selection is None:
        return range(length)
    if isinstance(selection, list):
        if any(index >= length for index in selection):
            raise ToolError(f"{label} contains an index outside the stored length {length}.")
        return selection
    stop = length if selection.stop is None else selection.stop
    if stop > length or selection.start > length:
        raise ToolError(f"{label} range exceeds the stored length {length}.")
    return range(selection.start, stop)


def _selected(result: StoredResult, selection: ReadSelection) -> Iterator[tuple[list, Any]]:
    if selection.view == "data":
        values = [(path, select(result.data, path)) for path in selection.paths]
        if selection.indices is not None:
            for _, value in values:
                if not is_sequence(value):
                    raise ToolError("indices requires a list at every selected path.")
                _indices(selection.indices, len(value), "indices")
        return _data_items(values, selection.indices)
    input_batch = result.input_batch()
    if selection.view == "inputs" and input_batch is None:
        raise ToolError("This result does not retain positional originating inputs.")
    options = {input_batch.field: input_batch} if selection.view == "inputs" else result.batches
    if not options:
        raise ToolError("This view requires a result with an outcome list.")
    if selection.paths == [[]]:
        chosen = list(options.values())
    else:
        chosen = []
        for path in selection.paths:
            if len(path) != 1 or path[0] not in options:
                raise ToolError(f"Choose the root or a known outcome field from {list(options)!r}.")
            chosen.append(options[path[0]])
    groups = [(batch, _indices(selection.indices, len(batch.outcomes.slots), "indices")) for batch in chosen]
    return (entry for batch, indices in groups for entry in _batch_items(result.data, batch, selection.view, indices))


def _data_items(values, indices: Indices | None):
    for path, value in values:
        if is_sequence(value):
            for index in _indices(indices, len(value), "indices"):
                yield [*path, index], value[index]
            if not value and indices is None:
                yield path, []
        else:
            yield path, value


def _included(slot, view: str) -> bool:
    if view == "successes":
        return slot.is_success
    return slot.is_error or slot.is_upstream_failed


def _batch_items(root: Mapping, batch, view: str, indices):
    """Tapir's own items (or a gap) at the selected positions; the slots only decide which are included."""
    items = root[batch.field]
    for index in indices:
        if view == "inputs":
            # A position that was never sent has no input; its gap says why.
            sent = batch.inputs[index]
            yield [batch.field, index], items[index] if sent is None else sent
        elif _included(batch.outcomes.slots[index], view):
            yield [batch.field, index], items[index]


def _pieces(path: list, value: Any, limit: int, skip: int = 0) -> Iterator[dict]:
    try:
        encode(value, limit, max_images=_MAX_READ_IMAGES)
    except ByteLimitExceeded:
        if isinstance(value, str):
            # Non-ASCII and JSON escapes can make one character take up to six bytes.
            width = max(1, limit // 6)
            for start in range(skip * width, len(value), width):
                yield {
                    "path": path,
                    "textOffset": start,
                    "textLength": len(value),
                    "value": value[start : start + width],
                }
        elif isinstance(value, Mapping):
            parts = chain.from_iterable(_pieces([*path, key], child, limit) for key, child in value.items())
            yield from islice(parts, skip, None)
        elif is_sequence(value):
            parts = chain.from_iterable(_pieces([*path, index], item, limit) for index, item in enumerate(value))
            yield from islice(parts, skip, None)
        elif not skip:
            yield {"path": path, "value": value}
    else:
        if not skip:
            yield {"path": path, "value": value}


def _entries(selected: Iterator, start: int, fragment: int, piece_limit: int) -> Iterator[tuple[tuple, dict]]:
    """Bounded entries in selection order, each with its continuation position (item, fragment)."""
    for item_number, (path, value) in enumerate(islice(selected, start, None), start):
        skip = fragment if item_number == start else 0
        for part_number, entry in enumerate(_pieces(path, value, piece_limit, skip), skip):
            yield (item_number, part_number), entry


def _fingerprint(result_handle: str, selection: ReadSelection) -> str:
    return hashlib.sha256(f"{result_handle}\n{selection.model_dump_json()}".encode()).hexdigest()[:16]


def _start(continuation: str | None, fingerprint: str) -> tuple[int, int]:
    """A continuation is "item.fragment.fingerprint"; it only resumes the same handle and selection."""
    if continuation is None:
        return 0, 0
    parts = continuation.split(".")
    if len(parts) == 3 and parts[2] == fingerprint and all(p.isascii() and p.isdecimal() for p in parts[:2]):
        return int(parts[0]), int(parts[1])
    raise ToolError("Invalid continuation for this result and selection. Reuse the same resultHandle and selection.")


# Room for the response envelope around the entries, including a continuation.
_ENVELOPE_BYTES = 256


def read_result(
    store: JobStore,
    result_handle: str,
    selection: ReadSelection,
    max_entries: int,
    continuation: str | None,
) -> CallToolResult:
    result: StoredResult = store.get_result(result_handle).result
    fingerprint = _fingerprint(result_handle, selection)
    start, fragment = _start(continuation, fingerprint)
    budget = store.settings.result_budget
    piece_limit = max(16, min(4096, budget.auto_bytes // 8))

    # Collect entries in one pass until an entry would cross a limit. Paths keep original
    # coordinates even when an outcome view leaves some positions out.
    records: list[tuple[tuple, dict]] = []
    next_position = None
    used_bytes, images = _ENVELOPE_BYTES, 0
    for position, entry in _entries(_selected(result, selection), start, fragment, piece_limit):
        encoded = encode(entry, max_images=_MAX_READ_IMAGES)
        size = len(encoded.text.encode()) + 1
        full = len(records) == max_entries or (
            records and (used_bytes + size > budget.auto_bytes or images + len(encoded.images) > _MAX_READ_IMAGES)
        )
        if full:
            next_position = position
            break
        records.append((position, entry))
        used_bytes, images = used_bytes + size, images + len(encoded.images)

    # The per-entry sums are estimates; verify the final response and shorten it if needed.
    while records:
        response = {"resultHandle": result_handle, "entries": [entry for _, entry in records], "truncated": False}
        if next_position is not None:
            response["truncated"] = True
            response["continuation"] = f"{next_position[0]}.{next_position[1]}.{fingerprint}"
        try:
            return encode(response, budget.auto_bytes, max_images=_MAX_READ_IMAGES).mcp()
        except ByteLimitExceeded:
            pass
        next_position = records.pop()[0]
    if next_position is None:
        return encode({"resultHandle": result_handle, "entries": [], "truncated": False}).mcp()
    raise ToolError(
        "This selection does not fit the inspection limits. Select a shorter path or raise the result limits."
    )
