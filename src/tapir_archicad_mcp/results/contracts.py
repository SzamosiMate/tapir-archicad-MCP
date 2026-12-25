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
    # A second answer to the items of the positional input, in the same order, such as the IDs of what was created.
    follows_input: bool = False


@dataclass(frozen=True)
class CommandMetadata:
    presentation: Presentation
    # It changes nothing: not the project, a file, the selection or a window. Only then can a long call be sent in parts
    # and lose the fields it does not take. A read without this is safe, but a write with it is not.
    only_reads: bool = False
    positional: Positional | None = None
    # Input lists the command matches with each other by position, so an item left out of one would shift the rest.
    paired_inputs: tuple[str, ...] = ()
    inline_if_true: str | None = None
    outcome_lists: tuple[OutcomeList, ...] = ()
    reason: str = ""
    reviewed: str = ""

    @property
    def lists_by_input(self) -> tuple[str, ...]:
        """The returned lists that have one entry for each item of the positional input."""
        if self.positional is None:
            return ()
        return (self.positional.output_field, *(other.field for other in self.outcome_lists if other.follows_input))
