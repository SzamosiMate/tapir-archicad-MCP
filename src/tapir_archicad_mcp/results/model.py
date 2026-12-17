"""The retained result graph and lazy views shared by references and inspection."""

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ImageContent
from multiconn_archicad.utilities.results.batch_results import BatchError, BatchResult, BatchSlot, SlotState
from pydantic import BaseModel, JsonValue

# Rendering multiconn outcomes as JSON-compatible values.


def json_value(value: Any) -> Any:
    return value.model_dump(mode="json", by_alias=True, exclude_unset=True) if isinstance(value, BaseModel) else value


def is_sequence(value: Any) -> bool:
    return isinstance(value, Sequence) and not isinstance(value, (str, bytes))


@dataclass(frozen=True)
class Gap:
    """A position of a forwarded batch that was never sent to Archicad. Only handles hold gaps."""

    state: str

    def data(self) -> dict:
        return {"skipped": self.state}


def as_argument(value: Any) -> JsonValue:
    """Turn a stored value, including retained images, into a plain JSON argument."""
    if isinstance(value, Gap):
        raise ToolError(f"The selection contains a position that was never sent to Archicad ({value.state}).")
    if isinstance(value, ImageContent):
        return value.data
    if isinstance(value, Mapping):
        return {key: as_argument(item) for key, item in value.items()}
    if is_sequence(value):
        return [as_argument(item) for item in value]
    return json_value(value)


def state_name(state: SlotState) -> str:
    return "failed" if state is SlotState.ERROR else state.value


# Stored results.


@dataclass(frozen=True)
class Axis:
    """A positional call's slots before dispatch, and the concrete input submitted for each successful slot."""

    outcomes: BatchResult
    inputs: tuple


@dataclass(frozen=True)
class Batch:
    """The internal slots of an outcome list. The stored data keeps Tapir's own items at the same positions.

    Positional batches also keep their originating inputs.
    """

    field: str
    outcomes: BatchResult
    inputs: tuple | None = None
    input_identity_fields: tuple[str, ...] = ()
    output_identity_fields: tuple[str, ...] = ()


@dataclass(frozen=True)
class StoredResult:
    data: Mapping[str, Any]
    summary: dict
    batches: Mapping[str, Batch] = field(default_factory=dict)

    def input_batch(self) -> Batch | None:
        """The positional batch that retained its originating inputs, if any."""
        return next((batch for batch in self.batches.values() if batch.inputs is not None), None)


# Summaries computed once while normalizing.


class OutcomeSummary:
    MAX_GROUPS = 8
    MAX_TEXT = 220

    def __init__(self):
        self.totals = dict.fromkeys(map(state_name, SlotState), 0)
        self.groups: dict[tuple, dict] = {}
        self.omitted = Counter()

    def add(self, slot: BatchSlot, unit: str):
        state = state_name(slot.state)
        self.totals[state] += 1
        if slot.is_error:
            self.add_error(slot.error, state, unit)

    def add_error(self, error: BatchError, state: str, unit: str):
        key = (state, unit, error.code)
        if key in self.groups:
            self.groups[key]["count"] += 1
        elif len(self.groups) < self.MAX_GROUPS:
            # Escape control characters through normal JSON serialization and bound the sample.
            message = " ".join(error.message[: self.MAX_TEXT].split())
            self.groups[key] = {
                "state": state,
                "unit": unit,
                "code": error.code[: self.MAX_TEXT] if isinstance(error.code, str) else error.code,
                "count": 1,
                "message": message,
            }
        else:
            self.omitted[key] += 1

    def data(self) -> dict:
        return {
            "outcomes": self.totals,
            "errorGroups": list(self.groups.values()),
            "omittedErrorGroups": len(self.omitted),
            "omittedErrors": sum(self.omitted.values()),
        }
