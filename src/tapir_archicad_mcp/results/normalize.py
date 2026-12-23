"""Build the stored result of a command and summarize its outcomes once."""

from __future__ import annotations

import typing
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from multiconn_archicad.utilities.results.batch_results import BatchResult, SlotState, normalize_error
from pydantic import BaseModel, ValidationError

from tapir_archicad_mcp.results.contracts import CommandMetadata
from tapir_archicad_mcp.results.model import (
    GAP,
    Batch,
    OutcomeSummary,
    StoredResult,
    is_sequence,
    json_value,
)
from tapir_archicad_mcp.tool_results import retain_images

if TYPE_CHECKING:
    # The registry module imports the tools package, which imports this module.
    from tapir_archicad_mcp.tools.tool_registry import ToolRegistryEntry


def normalize(entry: ToolRegistryEntry, raw: Any, axis: Batch | None) -> StoredResult:
    data = json_value(raw) if raw is not None else {}
    if not isinstance(data, dict):
        raise TypeError("Expected an object as the command result.")
    data = retain_images(entry, data)

    batches = {}
    summary = OutcomeSummary()
    for declaration in entry.metadata.outcome_lists:
        if (values := data.get(declaration.field)) is not None:
            batch = Batch(BatchResult.from_items(_outcomes(entry, declaration.field, values)))
            batches[declaration.field] = batch
            for slot in batch.outcomes.slots:
                summary.add(slot, declaration.unit)

    contract = entry.metadata.positional
    # The list is absent when the whole response is an error, as ImportAttributesFromProject can answer.
    if contract and (raw := data.get(contract.output_field)) is not None:
        values = _outcomes(entry, contract.output_field, raw)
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
        batches[contract.output_field] = Batch(outcomes, axis.inputs if axis is not None else None, contract.cells)
        # The positional summary covers its aligned list only.
        summary = OutcomeSummary()
        for slot in outcomes.slots:
            summary.add(slot, "item")
        return StoredResult(
            {**data, contract.output_field: items},
            {"kind": "positional", "itemCount": len(outcomes.slots), "outcomeUnit": "item", **summary.data(), **notice},
            batches,
        )

    ordinary = _ordinary_summary(data, entry.metadata)
    if batches:
        ordinary.update(
            {
                "outcomeUnit": entry.metadata.outcome_lists[0].unit,
                "itemCount": ordinary.get("itemCount", sum(len(b.outcomes.slots) for b in batches.values())),
                **summary.data(),
            }
        )
    return StoredResult(data, ordinary, batches)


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


def _outcome(entry: ToolRegistryEntry, field: str, value):
    if normalize_error(value) is not None or not isinstance(value, Mapping) or "error" not in value:
        return value
    for adapter in entry.error_adapters[field]:
        try:
            return adapter.validate_python(value)
        except ValidationError:
            continue
    raise ValueError(f"Unrecognized item error in the declared {field} outcome list.")


def _outcomes(entry: ToolRegistryEntry, field: str, values) -> list:
    if not isinstance(values, list):
        raise TypeError(f"Expected an array in the declared {field} outcome list.")
    return [_outcome(entry, field, value) for value in values]


def _ordinary_summary(data: Mapping, metadata: CommandMetadata) -> dict:
    summary: dict[str, Any] = {"kind": "ordinary", "dataType": "object"}
    if metadata.count_field and is_sequence(items := data.get(metadata.count_field)):
        summary["itemCount"] = len(items)
    return summary
