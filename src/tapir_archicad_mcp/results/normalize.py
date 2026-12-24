"""Build the stored result of a command and summarize its outcomes once."""

from __future__ import annotations

import typing
from collections.abc import Mapping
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
    data = json_value(raw) if raw is not None else {}
    if not isinstance(data, dict):
        raise TypeError("Expected an object as the command result.")
    data = retain_images(entry, data)
    for field, schema in schemas.items():
        # Only items that report success must say something. A read may have nothing to say about an element.
        if "success" in schema.returned and isinstance(data.get(field), list):
            data[field] = [_UNANSWERED if item == {} else item for item in data[field]]

    batches = {}
    summary = OutcomeSummary()
    for declaration in entry.metadata.outcome_lists:
        if (values := data.get(declaration.field)) is not None:
            batch = Batch(BatchResult.from_items(_outcomes(declaration.field, values)))
            batches[declaration.field] = batch
            _count(summary, batch, declaration.unit)

    contract = entry.metadata.positional
    # The list is absent when the whole response is an error, as ImportAttributesFromProject can answer.
    if contract and (raw := data.get(contract.output_field)) is not None:
        values = _outcomes(contract.output_field, raw)
        notice = {}
        if axis is not None and len(values) != (sent := axis.outcomes.count(SlotState.SUCCESS)):
            # The command has already run, so its answer is kept without matching it to the inputs.
            notice["warning"] = f"Archicad returned {len(values)} results for {sent} items; they may not line up."
            axis = None
        if axis is None:
            outcomes, items = BatchResult.from_items(values), raw
        else:
            # Archicad answered the sent positions only; the others become gaps in Tapir's own list.
            outcomes = axis.outcomes.project_successes(values)
            answers = iter(raw)
            items = [next(answers) if sent.is_success else GAP for sent in axis.outcomes.slots]
        batches[contract.output_field] = Batch(outcomes, axis.inputs if axis is not None else None)
        # The positional summary covers its aligned list only.
        summary = OutcomeSummary()
        _count(summary, batches[contract.output_field], "item")
        return StoredResult(
            {**data, contract.output_field: items},
            {"kind": "positional", "itemCount": len(outcomes.slots), "outcomeUnit": "item", **summary.data(), **notice},
            batches,
            schemas,
        )

    ordinary: dict[str, Any] = {"kind": "ordinary"}
    if batches:
        ordinary |= {
            "outcomeUnit": entry.metadata.outcome_lists[0].unit,
            "itemCount": sum(len(batch.outcomes.slots) for batch in batches.values()),
            **summary.data(),
        }
    return StoredResult(data, ordinary, batches, schemas)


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


def _count(summary: OutcomeSummary, batch: Batch, unit: str) -> None:
    for slot in batch.outcomes.slots:
        summary.add(slot, unit)
        if slot.is_success and (error := item_error(slot.value)) is not None:
            summary.add_error(_batch_error(error), "partial", unit)
