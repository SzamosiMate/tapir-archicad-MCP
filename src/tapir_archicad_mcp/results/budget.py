"""Compact JSON and the size limits of delivered and read results."""

import json
from dataclasses import dataclass

JSON_ENCODER = json.JSONEncoder(ensure_ascii=False, separators=(",", ":"), allow_nan=False)


@dataclass(frozen=True)
class ResultBudget:
    """UTF-8 limits of compact JSON. Compact JSON averages about four bytes per token."""

    auto_bytes: int = 32 * 1024
    inline_bytes: int = 128 * 1024

    def __post_init__(self) -> None:
        if not 0 < self.auto_bytes <= self.inline_bytes:
            raise ValueError("Result limits must be positive, and the auto limit cannot exceed the inline limit.")
