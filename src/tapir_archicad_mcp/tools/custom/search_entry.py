"""Common searchable fields and presentation for command discovery."""

import re
from dataclasses import dataclass
from functools import cached_property

from pydantic import BaseModel

from tapir_archicad_mcp.search_terms import search_terms


def normalize_title(text: str) -> str:
    """Compare CreateLabels, create_labels and Create Labels as the same phrase."""
    words = re.sub(r"(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", text)
    return " ".join(words.replace("_", " ").casefold().split())


class RankedCommand(BaseModel):
    name: str
    description: str


@dataclass(frozen=True)
class SearchEntry:
    identifier: str
    group: str
    title: str
    description: str

    @property
    def seen_key(self) -> str:
        return self.identifier

    @cached_property
    def normalized_title(self) -> str:
        return normalize_title(self.title)

    @cached_property
    def title_terms(self) -> frozenset[str]:
        return frozenset(search_terms(self.normalized_title) | search_terms(self.group))

    @cached_property
    def description_terms(self) -> frozenset[str]:
        return frozenset(search_terms(self.description))

    @property
    def browse_label(self) -> str:
        return self.identifier

    def match(self) -> RankedCommand:
        return RankedCommand(name=self.identifier, description=self.description)
