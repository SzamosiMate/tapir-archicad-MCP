"""Runtime command contracts. The maintained table imports only this module."""

from dataclasses import dataclass
from enum import StrEnum


class Presentation(StrEnum):
    SIZE_BASED = "size_based"
    HANDLE_PREFERRED = "handle_preferred"


@dataclass(frozen=True)
class Positional:
    """One ordered API outcome per submitted item on the controlling axis."""

    input_field: str
    output_field: str
    error_types: tuple[str, ...]
    # Forwarding an item keeps only these fields, e.g. elementId of a write input.
    input_identity_fields: tuple[str, ...] = ()
    output_identity_fields: tuple[str, ...] = ()
    # Result models whose fields a caller can deselect; their schema drops "required".
    partial_output_types: tuple[str, ...] = ()


@dataclass(frozen=True)
class OutcomeList:
    """A returned list of outcomes with no established input correspondence."""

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
