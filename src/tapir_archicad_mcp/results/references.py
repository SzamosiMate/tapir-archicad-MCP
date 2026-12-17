"""Result references, and the preparation that resolves them before a command's arguments are validated.

Preparation walks the raw JSON arguments, never the command models. Each `{"$handle": ...}` object is replaced
by the stored data it selects; everything else stays literal. The concrete arguments then pass the command's
ordinary validation.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Annotated, Any, Literal

from mcp.server.mcpserver.exceptions import ToolError
from multiconn_archicad.utilities.results.batch_results import BatchResult, BatchSlot
from pydantic import BaseModel, ConfigDict, Field, StrictStr, ValidationError

from tapir_archicad_mcp.jobs import JobStore
from tapir_archicad_mcp.results.contracts import Positional
from tapir_archicad_mcp.results.model import Axis, Batch, Gap, StoredResult, as_argument, is_sequence
from tapir_archicad_mcp.validation_errors import format_validation_error

if TYPE_CHECKING:
    # The registry module imports the tools package, which imports this module.
    from tapir_archicad_mcp.tools.tool_registry import ToolRegistryEntry

Index = Annotated[int, Field(strict=True, ge=0)]
Path = Annotated[list[StrictStr | Index], Field(max_length=64)]


class ResultReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    handle: str = Field(alias="$handle", pattern=r"^result:", max_length=100, description="A retained resultHandle.")
    path: Path = Field(default_factory=list, description="Field names and zero-based indices. Omit for the root.")
    view: Literal["output", "inputs"] = Field(
        "output",
        description=(
            "Select output values, or successful originating inputs for a positional result. "
            "Select the positional result field to forward its successful items with their alignment."
        ),
    )


def select(root: Any, path: list[str | int] | tuple) -> Any:
    current = root
    for index, part in enumerate(path):
        if isinstance(current, Gap):
            raise ToolError(f"Position {list(path[:index])!r} was never sent to Archicad ({current.state}).")
        if (
            isinstance(part, str)
            and isinstance(current, Mapping)
            and part in current
            or isinstance(part, int)
            and is_sequence(current)
            and part < len(current)
        ):
            current = current[part]
        else:
            raise ToolError(f"No stored value at path {list(path[: index + 1])!r}. Check the field name or index.")
    return current


@dataclass(frozen=True)
class PreparedCall:
    arguments: BaseModel
    axis: Axis | None = None
    # A result built from references is always delivered by handle, so its gaps never reach the agent inline.
    referenced: bool = False


def prepare_call(name: str, entry: ToolRegistryEntry, arguments: dict, store: JobStore) -> PreparedCall:
    resolved: list[tuple] = []
    forwarded: dict[tuple, Batch] = {}

    def resolve(raw: Any, destination: tuple) -> Any:
        if isinstance(raw, list):
            return [resolve(item, (*destination, index)) for index, item in enumerate(raw)]
        if not isinstance(raw, dict):
            return raw
        if "$handle" not in raw:
            return {key: resolve(value, (*destination, key)) for key, value in raw.items()}
        ref = _reference(raw, destination)
        source: StoredResult = store.get_result(ref.handle).result
        resolved.append(destination)
        if (batch := _forwarded_batch(source, ref)) is not None:
            forwarded[destination] = batch
            return _successful_items(batch, ref.view)
        return as_argument(select(source.data, ref.path))

    concrete = dict(arguments)
    if "params" in concrete:
        concrete["params"] = resolve(concrete["params"], ("params",))
    try:
        validated = entry.arguments_model.model_validate(concrete)
    except ValidationError as exc:
        detail = format_validation_error(name, exc)
        if resolved:
            detail = f"Resolved result references at {', '.join(repr(list(path)) for path in resolved)}. {detail}"
        raise ToolError(detail) from None
    axis = _axis(entry.metadata.positional, concrete.get("params"), forwarded, validated)
    return PreparedCall(validated, axis, bool(resolved))


def _reference(raw: dict, destination: tuple) -> ResultReference:
    handle = raw["$handle"]
    if isinstance(handle, str) and handle.startswith("job:"):
        raise ToolError("A reference requires a resultHandle. Poll the jobHandle with archicad_get_job.")
    try:
        return ResultReference.model_validate(raw)
    except ValidationError as exc:
        raise ToolError(format_validation_error(f"result reference at {list(destination)}", exc)) from None


def _forwarded_batch(source: StoredResult, ref: ResultReference) -> Batch | None:
    """The batch whose successful items a reference forwards, or None for an ordinary value."""
    if ref.view == "inputs":
        batch = source.input_batch()
        if batch is None:
            raise ToolError("This result has no originating input list. Select a result field using view='output'.")
        if ref.path not in ([], [batch.field]):
            raise ToolError(
                "Use view='inputs' with the positional result field or omit path for its originating inputs."
            )
        return batch
    return source.batches.get(ref.path[0]) if len(ref.path) == 1 else None


def _successful_items(batch: Batch, view: str) -> list:
    fields = batch.input_identity_fields if view == "inputs" else batch.output_identity_fields
    values = []
    for index, slot in batch.outcomes.iter_slots():
        if not slot.is_success:
            continue
        value = as_argument(batch.inputs[index] if view == "inputs" else slot.value)
        if fields:
            # Some read commands allow callers to omit identifier fields in a field selection.
            if not isinstance(value, dict) or not all(field in value for field in fields):
                raise ToolError(
                    "The stored item omits its identifier. Request the identifier field or use view='inputs'."
                )
            value = {field: value[field] for field in fields}
        values.append(value)
    return values


def _axis(contract: Positional | None, params: Any, forwarded: dict, validated: BaseModel) -> Axis | None:
    """The positions a positional call submits: a forwarded batch's slots, or one success per literal item."""
    if contract is None or not isinstance(params, dict):
        return None
    if (source := forwarded.get(("params", contract.input_field))) is not None:
        outcomes = source.outcomes
    elif isinstance(submitted := params.get(contract.input_field), list):
        outcomes = BatchResult(tuple(BatchSlot.success(None) for _ in submitted))
    else:
        return None
    # Keep the validated inputs, including the aliases and coercions used at dispatch.
    dumped = validated.params.model_dump(mode="json", by_alias=True, exclude_none=True)
    compact = iter(dumped[contract.input_field])
    return Axis(outcomes, tuple(next(compact) if slot.is_success else None for slot in outcomes.slots))
