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
    # Result models whose fields a caller can deselect; their schema drops "required".
    partial_output_types: tuple[str, ...] = ()


@dataclass(frozen=True)
class OutcomeList:
    """Another returned list with item errors: one that follows no single input list, or a side result such as the
    outcome per searched database."""

    field: str
    unit: str = "item"


@dataclass(frozen=True)
class CommandMetadata:
    presentation: Presentation
    positional: Positional | None = None
    # Input lists the command matches with each other by position, so an item left out of one would shift the rest.
    paired_inputs: tuple[str, ...] = ()
    inline_if_true: str | None = None
    outcome_lists: tuple[OutcomeList, ...] = ()
    reason: str = ""
    reviewed: str = ""
