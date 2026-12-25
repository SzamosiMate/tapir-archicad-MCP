"""Large reads in parts, so neither Archicad nor the server has to hold the whole answer at once."""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from mcp.server.mcpserver.exceptions import ToolError
from multiconn_archicad.utilities.results.batch_results import BatchResult
from pydantic import BaseModel

from tapir_archicad_mcp.results.model import Batch, ListSchema, OutcomeSummary, StoredResult
from tapir_archicad_mcp.results.normalize import align, clean, count_outcomes, positional_summary
from tapir_archicad_mcp.results.storage import InputSource, Storage, stored

if TYPE_CHECKING:
    # The registry module imports the tools package, which imports this module.
    from tapir_archicad_mcp.tools.tool_registry import ToolRegistryEntry

# More commands than this were never seen waiting in Archicad's queue.
MAX_PARTS = 1000


@dataclass(frozen=True)
class Part:
    """Some of the items of a call: the parameters to send, and the positions they stand for."""

    params: BaseModel
    axis: Batch
    start: int


def can_split(entry: ToolRegistryEntry) -> bool:
    """A command that only reads, and returns nothing but one result per item."""
    contract, output = entry.metadata.positional, entry.output_model
    if contract is None or not entry.metadata.only_reads:
        return False
    if entry.metadata.paired_inputs or not (isinstance(output, type) and issubclass(output, BaseModel)):
        return False
    fields = {info.alias or name for name, info in output.model_fields.items()}
    return fields <= {contract.output_field, "cancelled"}


def split(entry: ToolRegistryEntry, params: BaseModel, axis: Batch | None, size: int) -> list[Part]:
    """Parts with up to `size` items to send, or none if the call is made as it is."""
    if axis is None or not can_split(entry):
        return []
    field = entry.metadata.positional.input_field
    items = getattr(params, field)
    size = max(size, math.ceil(len(items) / MAX_PARTS))
    if len(items) <= size:
        return []

    parts = []
    # Slot indices include skipped inputs. The command's item indices count only items sent.
    slot_start = item_start = sent = 0

    def add_part(slot_end: int) -> None:
        # Positions that are not sent belong to the part of the item before them.
        slots = slice(slot_start, slot_end)
        batch = Batch(BatchResult(axis.outcomes.slots[slots]), axis.inputs[slots])
        part_params = params.model_copy(update={field: items[item_start:sent]})
        parts.append(Part(part_params, batch, slot_start))

    for index, slot in enumerate(axis.outcomes.slots):
        if not slot.is_success:
            continue
        if sent - item_start == size:
            add_part(index)
            slot_start, item_start = index, sent
        sent += 1
    add_part(len(axis.outcomes.slots))
    return parts


def store_parts(
    entry: ToolRegistryEntry,
    parts: list[Part],
    answers: Iterable[tuple[Part, Any]],
    schemas: Mapping[str, ListSchema],
    max_bytes: int,
    report: Callable[[int, int], None],
) -> StoredResult:
    """Store each answer as it arrives, in any order. It is the command's result, or the error of a part that failed.

    `report` gets the number of items that were answered so far, and of all items.
    """
    field = entry.metadata.positional.output_field
    storage = Storage(max_bytes)
    summary = OutcomeSummary()
    others: dict[str, Any] = {}
    total = sum(len(part.axis.outcomes.slots) for part in parts)
    errors = []

    def rows() -> Iterator[tuple[int, bool, Any, Any]]:
        done = 0
        report(done, total)
        for part, answer in answers:
            sent = len(getattr(part.params, entry.metadata.positional.input_field))
            data = {} if isinstance(answer, Exception) else clean(entry, answer, schemas)
            values = data.pop(field, None)
            if not isinstance(answer, Exception) and (values is None or len(values) != sent):
                # Only this part is lost, because the others still line up with their inputs.
                answer = ToolError(f"Archicad returned {len(values or ())} results for {sent} items.")
            if isinstance(answer, Exception):
                errors.append(answer)
                values = [
                    {"error": {"code": getattr(answer.__cause__, "code", None) or 0, "message": str(answer)}}
                ] * sent
            others.update(data)
            batch, items = align(field, values, part.axis)
            count_outcomes(summary, batch, "item")
            answered = zip(batch.outcomes.slots, batch.inputs, items, strict=True)
            for position, (slot, given, item) in enumerate(answered, part.start):
                yield position, slot.is_success, given, item
            done += len(items)
            report(done, total)

    storage.add_list(field, rows(), schemas.get(field) or ListSchema(), input_source=InputSource.COMMAND)
    if len(errors) == len(parts):
        raise errors[0]
    for name, value in others.items():
        storage.add_value(name, value)
    return stored(StoredResult({}, positional_summary(total, summary), {}, schemas), storage, (field,))
