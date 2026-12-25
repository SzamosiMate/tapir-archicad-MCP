"""The retained result of a command, shared by references and inspection."""

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from functools import cached_property
from typing import Any, ClassVar

from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ImageContent
from multiconn_archicad.utilities.results.batch_results import BatchError, BatchResult, BatchSlot, SlotState
from pydantic import BaseModel, JsonValue

# Rendering multiconn outcomes as JSON-compatible values.


def json_value(value: Any) -> Any:
    return value.model_dump(mode="json", by_alias=True, exclude_unset=True) if isinstance(value, BaseModel) else value


_SCALARS = (str, bytes, int, float, dict, type(None))


def is_sequence(value: Any) -> bool:
    # The plain types first: checking against an abstract class is slow, and this runs for every stored value.
    return not isinstance(value, _SCALARS) and isinstance(value, (list, tuple, Sequence))


def item_error(item: Any) -> Mapping | None:
    """The error a returned item carries, whatever else is in it."""
    error = item.get("error") if isinstance(item, (dict, Mapping)) else None
    return error if isinstance(error, (dict, Mapping)) and isinstance(error.get("message"), str) else None


class Gap:
    """A position of a forwarded batch that was never sent, because its source had failed. Only handles hold gaps."""

    data: ClassVar[dict] = {"skipped": "upstream_failed"}


GAP = Gap()


def as_argument(value: Any) -> JsonValue:
    """Turn a stored value, including retained images, into a plain JSON argument."""
    if isinstance(value, Gap):
        raise ToolError("The selection contains a position that was never sent to Archicad.")
    if value is None:
        # A command reads a null as a field that was left out, and can then do something else, such as skip a dry run.
        raise ToolError("The selection contains a null. Leave the field out, or select a row that is complete.")
    if isinstance(value, ImageContent):
        return value.data
    if isinstance(value, Mapping):
        return {key: as_argument(item) for key, item in value.items()}
    if is_sequence(value):
        return [as_argument(item) for item in value]
    return json_value(value)


# The outcomes a command item can have. Nothing here filters, so multiconn's filtered state never occurs.
OUTCOMES = {
    SlotState.SUCCESS: "success",
    SlotState.ERROR: "failed",
    SlotState.UPSTREAM_FAILED: "upstream_failed",
}


# Stored results.


@dataclass(frozen=True)
class Batch:
    """The internal slots of an outcome list. The stored data keeps Tapir's own items at the same positions.

    Positional batches also keep the input at each position. One that was never sent keeps its source's input, or None
    when the source has none. While a call is prepared, `outcomes` are the source's slots and tell which are sent.
    """

    outcomes: BatchResult
    inputs: tuple | None = None

    @property
    def all_skipped(self) -> bool:
        """There were items, but none can be sent. A list that was empty from the start is for Tapir to answer."""
        slots = self.outcomes.slots
        return bool(slots) and not any(slot.is_success for slot in slots)


@dataclass(frozen=True)
class ListSchema:
    """The fields the items of a returned list can have. They fix the column names, whatever the data holds."""

    # The sent fields are the keys.
    sent: Mapping[str, Any] = field(default_factory=dict)
    returned: tuple[str, ...] = ()
    # The fields of the entries of each list inside an item.
    entries: Mapping[str, tuple[str, ...]] = field(default_factory=dict)

    @cached_property
    def _fields(self) -> frozenset[str]:
        return frozenset((*self.sent, *self.returned))

    def null_field(self, field: str) -> str:
        """A null does not show that a list belongs there. Its column still has the name of the list."""
        return f"{field}[]" if field not in self._fields and f"{field}[]" in self._fields else field

    def column(self, field: str) -> str:
        """A returned field that has the name of a sent one gets a name of its own."""
        return f"result.{field}" if field in self.sent else field

    def columns(self) -> list[str]:
        return [*self.sent, *map(self.column, self.returned)]


@dataclass(frozen=True)
class StoredResult:
    data: Mapping[str, Any]
    summary: dict
    batches: Mapping[str, Batch] = field(default_factory=dict)
    schemas: Mapping[str, ListSchema] = field(default_factory=dict)
    # Bytes on disk, once it is stored.
    size: int = 0


# Summaries computed once while normalizing.


class OutcomeSummary:
    MAX_GROUPS = 8
    MAX_TEXT = 220

    def __init__(self):
        self.totals = dict.fromkeys(OUTCOMES.values(), 0)
        self.groups: dict[tuple, dict] = {}
        self.omitted = Counter()

    def add(self, slot: BatchSlot, unit: str):
        state = OUTCOMES[slot.state]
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
