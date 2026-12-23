"""Runtime command contracts. The maintained table imports only this module."""

from dataclasses import dataclass
from enum import StrEnum


class Presentation(StrEnum):
    SIZE_BASED = "size_based"
    HANDLE_PREFERRED = "handle_preferred"


@dataclass(frozen=True)
class Positional:
    """One result per item of the input list, in input order. This is the general rule for Tapir commands."""

    input_field: str
    output_field: str
    error_types: tuple[str, ...]
    # Result models whose fields a caller can deselect; their schema drops "required".
    partial_output_types: tuple[str, ...] = ()
    # Property reads: the field of each result that lists one property value per requested property.
    cells: str | None = None


@dataclass(frozen=True)
class OutcomeList:
    """A returned list of outcomes that does not follow an input list. The entry's reason says why."""

    field: str
    error_types: tuple[str, ...]
    unit: str = "item"


@dataclass(frozen=True)
class CommandMetadata:
    presentation: Presentation
    positional: Positional | None = None
    # A handle-preferred result with a non-list count_field (a count-only variant) is delivered by size.
    count_field: str | None = None
    summary_fields: tuple[str, ...] = ()
    inline_if_true: str | None = None
    outcome_lists: tuple[OutcomeList, ...] = ()
    reason: str = ""
    reviewed: str = ""
