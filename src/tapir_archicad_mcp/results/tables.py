"""Turn retained results into flat table rows, and query rows back into nested items."""

import json
import re
from collections.abc import Callable, Mapping
from itertools import chain
from typing import Any

from mcp.server.mcpserver.exceptions import ToolError
from multiconn_archicad.utilities.results.batch_results import BatchSlot
from pydantic import Field

from tapir_archicad_mcp.results.model import Batch, StoredResult, as_argument, is_sequence
from tapir_archicad_mcp.results.references import Path, ResultReference, select

# Archicad's fixed, language-independent text for a property without a value.
UNDEFINED = "<Undefined>"
# Only plain field names nest. The name of an unnamed expression, such as max(w.fire), stays as it is.
_NESTED_NAME = re.compile(r"[^\W\d]\w*(\.[^\W\d]\w*)*(\[\])?")


class Table(ResultReference):
    """One table of a query: a list inside a retained result."""

    path: Path = Field(default_factory=list, description="Path of the list. Omit it when the result has only one.")
    columns: list[str] | None = Field(
        None, description="For property reads only: a name for each property, in the order they were read."
    )


# From stored items to table rows.


def flatten(item: Any, prefix: str = "") -> dict[str, Any]:
    """Nested fields become dotted names; lists become JSON text in a column ending in []."""
    if isinstance(item, Mapping):
        parts = (flatten(value, f"{prefix}.{key}" if prefix else key).items() for key, value in item.items())
        return dict(chain.from_iterable(parts))
    if is_sequence(item):
        return {f"{prefix or 'value'}[]": json.dumps(item, ensure_ascii=False)}
    return {prefix or "value": None if item == UNDEFINED else item}


def table_rows(name: str, table: Table, result: StoredResult) -> list[dict[str, Any]]:
    """One record per item: the input that was sent, the fields of its result, and its error."""
    path = table.path or _only_list(name, result)
    batch = result.batches.get(path[0]) if len(path) == 1 else None
    properties = _property_names(name, table.columns, batch)
    if batch is None:
        value = as_argument(select(result.data, path))
        return [flatten(item) for item in (value if is_sequence(value) else [value])]
    items = result.data[path[0]]
    if batch.inputs is items:
        # The rows of an earlier query are their own inputs.
        return [flatten(item) for item in items]
    inputs = batch.inputs or (None,) * len(items)
    return [
        _record(name, sent, slot, item, batch.cells, properties)
        for sent, slot, item in zip(inputs, batch.outcomes.slots, items, strict=True)
    ]


def _only_list(name: str, result: StoredResult) -> list[str]:
    lists = [field for field, value in result.data.items() if is_sequence(value)]
    if len(lists) > 1:
        raise ToolError(f"Table {name!r}: the result has several lists. Give the path of one: {lists}.")
    return lists


def _property_names(name: str, columns: list[str] | None, batch: Batch | None) -> list[str]:
    if batch is None or batch.cells is None:
        if columns is not None:
            raise ToolError(f"Table {name!r}: columns only name the properties of a property read. Leave them out.")
        return []
    if columns is None:
        raise ToolError(f"Table {name!r} is a property read. Give columns: a name for each property that was read.")
    if len({column.lower() for column in columns} - {"row", "error"}) != len(columns):
        raise ToolError(f"Table {name!r}: columns must be different from each other and from 'row' and 'error'.")
    return columns


def _record(name: str, sent: Any, slot: BatchSlot, item: Any, cells: str | None, properties: list[str]) -> dict:
    record = flatten(sent) if sent is not None else {}
    if clash := record.keys() & set(properties):
        raise ToolError(f"Table {name!r}: the column names {sorted(clash)} are already used by the input.")
    record |= dict.fromkeys(properties)
    if not slot.is_success:
        return record | {"error": slot.error.message if slot.is_error else "not sent"}
    if cells is not None:
        return record | _property_cells(name, item[cells], properties)
    for field, value in flatten(as_argument(item)).items():
        record[f"result.{field}" if field in record else field] = value
    return record


def _property_cells(name: str, cells: list, properties: list[str]) -> dict[str, Any]:
    if len(cells) != len(properties):
        raise ToolError(f"Table {name!r}: {len(cells)} properties were read, but {len(properties)} columns are named.")
    values, problems = {}, []
    for column, cell in zip(properties, cells, strict=True):
        if "error" in cell:
            problem = cell["error"]["message"]
        elif "propertyValue" not in cell:
            problem = "no value"
        else:
            value = cell["propertyValue"]["value"]
            problem = "undefined" if value == UNDEFINED else None
            values[column] = None if problem else value
        if problem:
            problems.append(f"{column}: {problem}")
    return values | {"error": "; ".join(problems) or None}


# From query rows to items.


def item_builder(names: list[str]) -> Callable[[tuple], Any]:
    """The reverse of flatten, for rows with these columns. A single column named value gives plain values."""
    if len(set(names)) != len(names):
        raise ToolError(f"The query returns two columns with the same name. Rename one with 'as': {names}.")
    if names == ["value"]:
        return lambda row: row[0]
    fields = {name: _field_path(name) for name in names}
    paths = set(fields.values())
    if len(paths) != len(names) or any(path[:end] in paths for path in paths for end in range(1, len(path))):
        raise ToolError(f"A column name is used both as a value and as a parent of other columns: {names}.")

    def build(row: tuple) -> dict:
        item: dict[str, Any] = {}
        for (name, (*parents, leaf)), value in zip(fields.items(), row, strict=True):
            node = item
            for parent in parents:
                node = node.setdefault(parent, {})
            node[leaf] = _parse_list(name, value) if name.endswith("[]") else value
        return item

    return build


def _field_path(name: str) -> tuple[str, ...]:
    return tuple(name.removesuffix("[]").split(".")) if _NESTED_NAME.fullmatch(name) else (name.removesuffix("[]"),)


def _parse_list(name: str, value: Any) -> Any:
    try:
        return None if value is None else json.loads(value)
    except (TypeError, ValueError):
        raise ToolError(f"Column {name!r} must hold JSON, because its name ends in [].") from None
