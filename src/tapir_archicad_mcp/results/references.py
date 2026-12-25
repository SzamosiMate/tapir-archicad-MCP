"""Result references, and the preparation that resolves them before a command's arguments are validated.

Preparation walks the raw JSON arguments, never the command models. Each `{"$handle": ...}` object is replaced
by the stored data it selects; everything else stays literal. The concrete arguments then pass the command's
ordinary validation. For a command that only reads, fields of the inserted data that it does not take are left out and
reported.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Annotated, Any

from mcp.server.mcpserver.exceptions import ToolError
from multiconn_archicad.utilities.results.batch_results import BatchResult, BatchSlot, SlotState
from pydantic import BaseModel, ConfigDict, Field, StrictStr, ValidationError

from tapir_archicad_mcp.command import Command
from tapir_archicad_mcp.jobs import JobStore
from tapir_archicad_mcp.results.contracts import Positional
from tapir_archicad_mcp.results.extra_fields import drop_extra_fields
from tapir_archicad_mcp.results.model import Batch, Gap, StoredResult, as_argument, is_sequence
from tapir_archicad_mcp.validation_errors import format_validation_error

Index = Annotated[int, Field(strict=True, ge=0)]
Path = Annotated[list[StrictStr | Index], Field(max_length=64)]
_LISTED_FIELDS = 30


class ResultReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    handle: str = Field(alias="$handle", pattern=r"^result:", max_length=100, description="A retained resultHandle.")
    path: Path = Field(default_factory=list, description="Field names and zero-based indices. Omit for the root.")


def select(root: Any, path: list[str | int] | tuple) -> Any:
    current = root
    for index, part in enumerate(path):
        if isinstance(current, Gap):
            raise ToolError(f"Position {list(path[:index])!r} was never sent to Archicad.")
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
            raise ToolError(f"No stored value at path {list(path[: index + 1])!r}. {_what_is_there(current)}")
    return current


def _what_is_there(value: Any) -> str:
    if isinstance(value, Mapping):
        return f"The fields there: {list(value)[:_LISTED_FIELDS]}."
    if is_sequence(value):
        return f"It is a list of {len(value)}, so give an index from 0."
    return "It is a single value, without fields or entries."


@dataclass(frozen=True)
class PreparedCall:
    """A call that is ready to be sent. It is made once, when everything in it is known."""

    command: Command
    arguments: BaseModel
    axis: Batch | None = None
    # A result built from references is always delivered by handle, so its gaps never reach the agent inline.
    referenced: bool = False
    # Incomplete rows left out of a list whose results cannot show them, counted by argument.
    not_sent: dict[str, int] = field(default_factory=dict)
    # Fields of the inserted data that the command does not take, by argument.
    ignored: dict[str, list[str]] = field(default_factory=dict)

    @property
    def port(self) -> int:
        return self.arguments.port

    @property
    def params(self) -> BaseModel | None:
        return getattr(self.arguments, "params", None)


def prepare_call(command: Command, arguments: dict, store: JobStore) -> PreparedCall:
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
        if len(ref.path) == 1 and (batch := source.batches.get(ref.path[0])) is not None:
            forwarded[destination] = batch
            return [as_argument(value) for value in batch.outcomes.successes]
        return as_argument(select(source.data, ref.path))

    concrete = dict(arguments)
    if "params" in concrete:
        concrete["params"] = resolve(concrete["params"], ("params",))
    contract = command.metadata.positional
    source = forwarded.get(("params", contract.input_field)) if contract else None
    # Nothing will be sent if every row of the list was skipped, so the command may ask for at least one.
    may_be_empty = contract.input_field if source and source.all_skipped else None
    validated, ignored = _validate(command, concrete, resolved, may_be_empty)
    axis = _axis(contract, concrete.get("params"), source, validated)
    return PreparedCall(
        command=command,
        arguments=validated,
        axis=axis,
        referenced=bool(resolved),
        not_sent=_not_sent(command, forwarded, axis),
        ignored=ignored,
    )


def _validate(
    command: Command, arguments: dict, resolved: list[tuple], may_be_empty: str | None
) -> tuple[BaseModel, dict]:
    try:
        return _validated(command, arguments, may_be_empty), {}
    except ValidationError as exc:
        # The message is about the data as it came, also if leaving out fields does not help.
        detail = format_validation_error(command.name, exc)
        # A write needs exact fields. Without a misspelled one it can do something else, such as remove a classification.
        ignored = drop_extra_fields(arguments, exc, resolved) if command.metadata.only_reads else {}
    if ignored:
        try:
            return _validated(command, arguments, may_be_empty), ignored
        except ValidationError:
            pass
    if resolved:
        detail = (
            f"Resolved result references at {', '.join(repr(list(path)) for path in resolved)}. {detail} "
            "Use result_transform to build items of the expected shape."
        )
    raise ToolError(detail)


def _validated(command: Command, arguments: dict, may_be_empty: str | None) -> BaseModel:
    try:
        return command.arguments_model.model_validate(arguments)
    except ValidationError as exc:
        if may_be_empty is None:
            raise
        if [(problem["type"], problem["loc"]) for problem in exc.errors()] != [("too_short", ("params", may_be_empty))]:
            raise
        # Everything else has passed the validation, so the arguments can be taken as they are.
        params = command.params_model.model_construct(**arguments["params"])
        return command.arguments_model.model_construct(**{**arguments, "params": params})


def _reference(raw: dict, destination: tuple) -> ResultReference:
    handle = raw["$handle"]
    if isinstance(handle, str) and handle.startswith("job:"):
        raise ToolError("A reference requires a resultHandle. Poll the jobHandle with archicad_get_job.")
    try:
        return ResultReference.model_validate(raw)
    except ValidationError as exc:
        raise ToolError(format_validation_error(f"result reference at {list(destination)}", exc)) from None


def _not_sent(command: Command, forwarded: dict, axis: Batch | None) -> dict[str, int]:
    metadata, counts = command.metadata, {}
    for destination, batch in forwarded.items():
        argument = ".".join(str(part) for part in destination[1:])
        total = len(batch.outcomes.slots)
        missing = total - batch.outcomes.count(SlotState.SUCCESS)
        if not missing:
            continue
        if argument in metadata.paired_inputs:
            raise ToolError(
                f"{command.name} matches the lists {' and '.join(metadata.paired_inputs)} by position, and {missing} of the "
                f"{total} rows for {argument} are incomplete. Select only complete rows for every one of these lists."
            )
        if axis is not None and argument == metadata.positional.input_field:
            continue
        if missing == total:
            raise ToolError(f"None of the {total} rows for {argument} is complete, so {command.name} was not called.")
        counts[argument] = missing
    return counts


def _axis(contract: Positional | None, params: Any, source: Batch | None, validated: BaseModel) -> Batch | None:
    """The positions a positional call submits: a forwarded batch's slots, or one success per literal item."""
    if contract is None or not isinstance(params, dict):
        return None
    prior_inputs = None
    if source is not None:
        outcomes, prior_inputs = source.outcomes, source.inputs
    elif isinstance(submitted := params.get(contract.input_field), list):
        outcomes = BatchResult(tuple(BatchSlot.success(None) for _ in submitted))
    else:
        return None
    # Keep the validated inputs, including the aliases and coercions used at dispatch.
    field = contract.input_field
    dumped = validated.params.model_dump(mode="json", by_alias=True, exclude_none=True, include={field})
    sent_items = iter(dumped[field])
    # A position that is not sent keeps the input its source knows, so a later query can tell which item it was.
    if prior_inputs is None:
        prior_inputs = (None,) * len(outcomes.slots)
    positions = zip(outcomes.slots, prior_inputs, strict=True)
    inputs = tuple(next(sent_items) if slot.is_success else prior for slot, prior in positions)
    return Batch(outcomes, inputs)
