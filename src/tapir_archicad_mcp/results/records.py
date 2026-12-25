"""One flat table row per returned item: how nested fields, sent inputs and errors become columns."""

import json
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from typing import Any

from mcp.types import ImageContent

from tapir_archicad_mcp.results.model import Gap, ListSchema, is_sequence, item_error

# Archicad's fixed, language-independent text for a property without a value.
UNDEFINED = "<Undefined>"


def leaves(item: Any, prefix: str = "") -> dict[str, Any]:
    """Nested fields become dotted names. A list stays whole, under a name ending in []."""
    return dict(_leaves(item, prefix))


def _leaves(item: Any, prefix: str) -> Iterator[tuple[str, Any]]:
    if item is None or isinstance(item, (str, int, float)):
        yield prefix or "value", None if item == UNDEFINED else item
    elif isinstance(item, (dict, Mapping)):
        for key, value in item.items():
            yield from _leaves(value, f"{prefix}.{key}" if prefix else key)
    elif is_sequence(item):
        yield f"{prefix or 'value'}[]", item
    else:
        yield prefix or "value", _plain(item)


def _plain(item: Any) -> Any:
    if isinstance(item, Mapping):
        return {key: _plain(value) for key, value in item.items()}
    if is_sequence(item):
        return [_plain(value) for value in item]
    if isinstance(item, ImageContent):
        return item.data
    return None if item == UNDEFINED else item


def cells(record: dict[str, Any]) -> dict[str, Any]:
    """What a table holds: a list becomes JSON text."""
    return {
        name: json.dumps(_plain(value), ensure_ascii=False) if is_sequence(value) else value
        for name, value in record.items()
    }


def item_fields(item: Any, schema: ListSchema) -> dict[str, Any]:
    """The leaves of an item, with the same names whether a list is there or null."""
    return {schema.null_field(name) if value is None else name: value for name, value in _leaves(item, "")}


def make_record(sent: Any, item: Any, schema: ListSchema) -> dict[str, Any]:
    """The input that was sent, the fields of its result, and its error."""
    record = item_fields(sent, schema) if sent is not None else {}
    if isinstance(item, Gap):
        return record | {"error": "not sent"}
    error = item_error(item)
    if error is not None:
        item = {key: value for key, value in item.items() if key != "error"}
    record |= {schema.column(name): value for name, value in item_fields(item, schema).items()}
    return record if error is None else record | {"error": error["message"]}


@dataclass
class Columns:
    """What the records of a list have in common, collected once while it is stored."""

    names: dict[str, None] = field(default_factory=dict)
    # The lists inside items without an error, and whether an entry of theirs has more than one field.
    lists: dict[str, bool] = field(default_factory=dict)
    good: bool = False

    def add(self, record: dict[str, Any]) -> None:
        if not record.keys() <= self.names.keys():
            self.names |= dict.fromkeys(record)
        if record.get("error") is None:
            self.good = True
            for name, value in record.items():
                if name.endswith("[]") and value is not None and not self.lists.get(name):
                    self.lists[name] = is_sequence(value) and any(map(_has_fields, value))


def _has_fields(entry: Any) -> bool:
    if item_error(entry) is not None:
        return False
    while isinstance(entry, dict) and len(entry) == 1:
        (entry,) = entry.values()
    return isinstance(entry, dict) and len(leaves(entry)) > 1


def column_names(fields: Mapping[str, Any]) -> list[str]:
    """Every table has its own row and error, so a field that is called row is renamed."""
    taken = {name.lower() for name in fields}
    row = "result.row"
    # A second select * finds the row of the first one already renamed.
    while row in taken:
        row = f"result.{row}"
    return ["row", *(row if name.lower() == "row" else name for name in fields if name != "error"), "error"]
