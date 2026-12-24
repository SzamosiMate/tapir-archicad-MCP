"""Inspect bounded pieces of a retained result without dispatching a command."""

import hashlib
import json
from collections.abc import Iterator, Mapping
from itertools import chain, islice
from typing import Any

from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult

from tapir_archicad_mcp.jobs import JobStore
from tapir_archicad_mcp.results.delivery import ByteLimitExceeded, encode
from tapir_archicad_mcp.results.model import StoredResult, is_sequence
from tapir_archicad_mcp.results.references import Path, select

_MAX_READ_IMAGES = 8


def _items(data: Any, path: list, start: int) -> Iterator[tuple[int, list, Any]]:
    """The selected value, or its entries when it is a list, from a position on."""
    value = select(data, path)
    if is_sequence(value) and value:
        return ((index, [*path, index], value[index]) for index in range(start, len(value)))
    return iter([(0, path, value)][start:])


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
    """Bounded entries in stored order, each with its continuation position (item, fragment)."""
    for item_number, path, value in selected:
        skip = fragment if item_number == start else 0
        for part_number, entry in enumerate(_pieces(path, value, piece_limit, skip), skip):
            yield (item_number, part_number), entry


def _fingerprint(result_handle: str, path: Path) -> str:
    return hashlib.sha256(f"{result_handle}\n{json.dumps(path)}".encode()).hexdigest()[:16]


def _start(continuation: str | None, fingerprint: str) -> tuple[int, int]:
    """A continuation is "item.fragment.fingerprint"; it only resumes the same handle and path."""
    if continuation is None:
        return 0, 0
    parts = continuation.split(".")
    if len(parts) == 3 and parts[2] == fingerprint and all(p.isascii() and p.isdecimal() for p in parts[:2]):
        return int(parts[0]), int(parts[1])
    raise ToolError("Invalid continuation for this result and path. Reuse the same resultHandle and path.")


# Room for the response envelope around the entries, including a continuation.
_ENVELOPE_BYTES = 256


def read_result(
    store: JobStore,
    result_handle: str,
    path: Path,
    max_entries: int,
    continuation: str | None,
) -> CallToolResult:
    result: StoredResult = store.get_result(result_handle).result
    fingerprint = _fingerprint(result_handle, path)
    start, fragment = _start(continuation, fingerprint)
    budget = store.settings.result_budget
    piece_limit = max(16, min(4096, budget.auto_bytes // 8))

    # Collect entries in one pass until an entry would cross a limit.
    records: list[tuple[tuple, dict]] = []
    next_position = None
    used_bytes, images = _ENVELOPE_BYTES, 0
    for position, entry in _entries(_items(result.data, path, start), start, fragment, piece_limit):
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
    raise ToolError("This value does not fit the inspection limits. Select a deeper path or raise the result limits.")
