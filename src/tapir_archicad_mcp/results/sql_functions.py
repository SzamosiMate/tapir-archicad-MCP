"""The functions that are added to SQLite: numbers, accented letters, text patterns and shapes."""

import math
import sqlite3
import statistics
import time
import unicodedata
from collections.abc import Callable
from typing import Any

import regex

from tapir_archicad_mcp.results.shapes import ShapeFunctions, Union

# A pattern can take forever on a single text.
MAX_PATTERN_SECONDS = 1


def _number(value: Any) -> float | None:
    """Python also reads 1_000 as a number, which would turn an ID into one."""
    try:
        number = float(value) if "_" not in str(value) else math.nan
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _text(function: Callable[[str], str]) -> Callable[[Any], Any]:
    return lambda value: function(value) if isinstance(value, str) else value


def _pattern(function: Callable[..., Any]) -> Callable[..., Any]:
    """Call it as function(pattern, x, …), with everything as text. Null stays null."""

    def call(*args: Any) -> Any:
        if None in args:
            return None
        pattern, *texts = map(str, args)
        try:
            return function(pattern, *texts)
        except regex.error as exc:
            raise ValueError(f"invalid pattern {pattern!r}: {exc}") from None
        except TimeoutError:
            raise ValueError(f"pattern {pattern!r} takes too long on one text, make it simpler") from None

    return call


@_pattern
def _matches(pattern: str, text: str) -> bool:
    return regex.search(pattern, text, timeout=MAX_PATTERN_SECONDS) is not None


@_pattern
def _extract(pattern: str, text: str) -> str | None:
    found = regex.search(pattern, text, timeout=MAX_PATTERN_SECONDS)
    return found and found[1 if found.re.groups else 0]


@_pattern
def _replace(pattern: str, text: str, new: str) -> str:
    return regex.sub(pattern, new, text, timeout=MAX_PATTERN_SECONDS)


class _Statistic:
    compute: Callable[[list[float]], float]
    minimum = 1

    def __init__(self) -> None:
        self.values: list[float] = []

    def step(self, value: Any) -> None:
        if (number := _number(value)) is not None:
            self.values.append(number)

    def finalize(self) -> float | None:
        return self.compute(self.values) if len(self.values) >= self.minimum else None


class Median(_Statistic):
    compute = staticmethod(statistics.median)


class Stddev(_Statistic):
    compute = staticmethod(statistics.stdev)
    minimum = 2


def _functions() -> dict[str, Callable]:
    shapes = ShapeFunctions()
    return {
        "num(x)": _number,
        "lower(x)": _text(str.lower),
        "upper(x)": _text(str.upper),
        # SQLite calls this one for `x regexp pattern`.
        "regexp(pattern, x)": _matches,
        "regexp_extract(x, pattern)": lambda x, pattern: _extract(pattern, x),
        "regexp_replace(x, pattern, new)": lambda x, pattern, new: _replace(pattern, x, new),
        "outline(points, arcs, holes)": shapes.outline,
        "st_area(shape)": shapes.area,
        "st_contains(shape, x, y)": shapes.contains,
        "st_distance(shape, x, y)": shapes.distance_to_point,
        "st_distance(a, b)": shapes.distance,
        "st_intersection(a, b)": shapes.intersection,
        "st_difference(a, b)": shapes.difference,
    }


_AGGREGATES: dict[str, Callable] = {"median(x)": Median, "stddev(x)": Stddev, "st_union(shape)": Union}
# As shown to the agent. The pattern is written second everywhere, although SQLite passes it to regexp first.
SIGNATURES = tuple(
    signature.replace("regexp(pattern, x)", "x regexp pattern") for signature in (*_functions(), *_AGGREGATES)
)


def add_functions(db: sqlite3.Connection, deadline: float, failures: list[str]) -> None:
    """SQLite only reports that a function failed. The reason goes to failures."""

    def guard(name: str, function: Callable) -> Callable:
        def call(*args: Any) -> Any:
            # SQLite checks the time only now and then, which is too late if every call is slow.
            if time.monotonic() > deadline:
                db.interrupt()
                return None
            try:
                return function(*args)
            except Exception as exc:
                failures.append(f"{name}: {exc}")
                raise

        return call

    def guarded(name: str, aggregate: Callable) -> Callable:
        class Guarded:
            def __init__(self) -> None:
                inner = aggregate()
                self.step, self.finalize = guard(name, inner.step), guard(name, inner.finalize)

        return Guarded

    for signature, function in _functions().items():
        name, count = _name_and_count(signature)
        db.create_function(name, count, guard(name, function), deterministic=True)
    for signature, aggregate in _AGGREGATES.items():
        name, count = _name_and_count(signature)
        db.create_aggregate(name, count, guarded(name, aggregate))


def _name_and_count(signature: str) -> tuple[str, int]:
    return signature.split("(")[0], signature.count(",") + 1


def _sort_key(text: str) -> tuple[str, str]:
    """Base letters first, so É sorts next to E instead of after Z."""
    folded = text.casefold()
    return "".join(c for c in unicodedata.normalize("NFKD", folded) if not unicodedata.combining(c)), folded


def collate_accents(left: str, right: str) -> int:
    a, b = _sort_key(left), _sort_key(right)
    return (a > b) - (a < b)
