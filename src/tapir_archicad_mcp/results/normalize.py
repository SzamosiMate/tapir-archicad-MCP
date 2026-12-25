"""Build the stored result of a command and summarize its outcomes once."""

from __future__ import annotations

import typing
from collections.abc import Mapping
from dataclasses import replace
from typing import TYPE_CHECKING, Any

from multiconn_archicad.utilities.results.batch_results import BatchError, BatchResult, SlotState
from pydantic import BaseModel

from tapir_archicad_mcp.results.model import (
    GAP,
    Batch,
    ListSchema,
    OutcomeSummary,
    StoredResult,
    item_error,
    json_value,
)
from tapir_archicad_mcp.tool_results import retain_images

if TYPE_CHECKING:
    # The registry module imports the tools package, which imports this module.
    from tapir_archicad_mcp.tools.tool_registry import ToolRegistryEntry


# Tapir returns an empty item for a write it dropped, such as the second of two values for the same property.
_UNANSWERED = {
    "error": {"code": 0, "message": "Archicad gave no answer for this item. Another item may have the same target."}
}


def normalize(
    entry: ToolRegistryEntry, raw: Any, axis: Batch | None, schemas: Mapping[str, ListSchema]
) -> StoredResult:
    if axis is None:
        # Nothing was sent, for example with a filter instead of a list, so the result fields need no other name.
        schemas = {name: replace(schema, sent={}) for name, schema in schemas.items()}
    data = clean(entry, raw, schemas)
    batches: dict[str, Batch] = {}
    warnings = []

    def add(field: str) -> None:
        # A list is absent when the whole response is an error, as ImportAttributesFromProject can answer.
        if (values := data.get(field)) is None:
            return
        positions = axis if field in entry.metadata.lists_by_input else None
        sent = positions.outcomes.count(SlotState.SUCCESS) if positions is not None else None
        if sent is not None and isinstance(values, list) and len(values) != sent:
            # The command has already run, so its answer is kept without matching it to the inputs.
            warnings.append(f"Archicad returned {len(values)} {field} for {sent} items; they may not line up.")
            positions = None
        batches[field], data[field] = align(field, values, positions)

    for declaration in entry.metadata.outcome_lists:
        add(declaration.field)
    summary = OutcomeSummary()
    if contract := entry.metadata.positional:
        add(contract.output_field)
        if (batch := batches.get(contract.output_field)) is not None:
            # The positional summary covers its own list only.
            count_outcomes(summary, batch, "item")
            notice = {"warning": " ".join(warnings)} if warnings else {}
            count = len(batch.outcomes.slots)
            return StoredResult(data, {**positional_summary(count, summary), **notice}, batches, schemas)

    for declaration in entry.metadata.outcome_lists:
        if (batch := batches.get(declaration.field)) is not None:
            count_outcomes(summary, batch, declaration.unit)

    ordinary: dict[str, Any] = {"kind": "ordinary"}
    if batches:
        ordinary |= {
            "outcomeUnit": entry.metadata.outcome_lists[0].unit,
            "itemCount": sum(len(batch.outcomes.slots) for batch in batches.values()),
            **summary.data(),
        }
    return StoredResult(data, ordinary, batches, schemas)


def clean(entry: ToolRegistryEntry, raw: Any, schemas: Mapping[str, ListSchema]) -> dict[str, Any]:
    """The answer as JSON data, with its images kept apart and an error where Tapir said nothing."""
    data = json_value(raw) if raw is not None else {}
    if not isinstance(data, dict):
        raise TypeError("Expected an object as the command result.")
    data = dict(retain_images(entry, data))
    for field, schema in schemas.items():
        # Only items that report success must say something. A read may have nothing to say about an element.
        if "success" in schema.returned and isinstance(data.get(field), list):
            data[field] = [_UNANSWERED if item == {} else item for item in data[field]]
    return data


def align(field: str, raw: Any, axis: Batch | None) -> tuple[Batch, list]:
    """The outcomes and items at the positions of the inputs, if these are known."""
    values = _outcomes(field, raw)
    if axis is None:
        return Batch(BatchResult.from_items(values)), raw
    # Archicad answered the sent positions only; the others become gaps in Tapir's own list.
    answers = iter(raw)
    items = [next(answers) if sent.is_success else GAP for sent in axis.outcomes.slots]
    return Batch(axis.outcomes.project_successes(values), axis.inputs), items


def positional_summary(count: int, summary: OutcomeSummary) -> dict[str, Any]:
    return {"kind": "positional", "itemCount": count, "outcomeUnit": "item", **summary.data()}


def skipped_response(entry: ToolRegistryEntry, params: BaseModel) -> dict:
    """The raw response of a positional call with no eligible item, which is never dispatched."""
    metadata = entry.metadata
    data: dict[str, Any] = {metadata.positional.output_field: []}
    # Other required lists of the result (e.g. GetElementConnections.connections) are empty as well.
    if isinstance(entry.output_model, type) and issubclass(entry.output_model, BaseModel):
        for name, info in entry.output_model.model_fields.items():
            if info.is_required() and typing.get_origin(info.annotation) is list:
                data.setdefault(info.alias or name, [])
    if metadata.inline_if_true and getattr(params, metadata.inline_if_true, None) is True:
        data[metadata.inline_if_true] = True
    return data


def _outcomes(field: str, items: Any) -> list:
    if not isinstance(items, list):
        raise TypeError(f"Expected an array in the declared {field} outcome list.")
    return [_outcome(item) for item in items]


def _outcome(item: Any) -> Any:
    """An item failed if there is nothing but flags next to its error. One with data, such as copies, is kept."""
    error = item_error(item)
    if error is None:
        return item
    has_data = any(not isinstance(value, bool | None) and value != [] for key, value in item.items() if key != "error")
    return item if has_data else _batch_error(error)


def _batch_error(error: Mapping) -> BatchError:
    return BatchError.from_message(error["message"], code=error.get("code", 0))


def count_outcomes(summary: OutcomeSummary, batch: Batch, unit: str) -> None:
    for slot in batch.outcomes.slots:
        summary.add(slot, unit)
        if slot.is_success and (error := item_error(slot.value)) is not None:
            summary.add_error(_batch_error(error), "partial", unit)
