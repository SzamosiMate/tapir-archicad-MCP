"""Turn retained results into flat table rows, and query rows back into nested items."""

import json
import re
from collections import Counter
from collections.abc import Callable, Iterator
from itertools import chain
from typing import Any

from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from tapir_archicad_mcp.results.contracts import CommandMetadata
from tapir_archicad_mcp.results.model import ListSchema, StoredResult, is_sequence, item_error
from tapir_archicad_mcp.results.records import Columns, cells, column_names, leaves, make_record
from tapir_archicad_mcp.results.references import Path, ResultReference, select
from tapir_archicad_mcp.results.storage import StoredList

_LISTED_COLUMNS = 100
# Only plain field names nest. The name of an unnamed expression, such as max(w.fire), stays as it is.
_NESTED_NAME = re.compile(r"[^\W\d]\w*(\.[^\W\d]\w*)*(\[\])?")


class Table(ResultReference):
    """One table of a query: a list inside a retained result."""

    path: Path = Field(default_factory=list, description="Path of the list. Omit it when the result has only one.")
    entryNames: list[str] | None = Field(
        None,
        description="Only for items with one list inside, such as property values: your own name for each entry of that "
        "list, for a property read one per property, in the order they were read. Not for choosing columns.",
    )


# From stored items to table rows.


def table_rows(name: str, table: Table, result: StoredResult) -> tuple[Iterator[dict[str, Any]], list[str]]:
    """The rows of a table, read one by one, and the columns it can have, so a query can use one without a value."""
    path = table.path or _only_list(name, result)
    value = select(result.data, path)
    if isinstance(value, StoredList):
        records, found, schema = value.records(), value.columns, value.schema
    else:
        # A value inside an item is small enough to be in memory.
        schema, found = ListSchema(), Columns()
        items = [make_record(None, item, schema) for item in (value if is_sequence(value) else [value])]
        for item in items:
            found.add(item)
        records = iter(items)
    if not table.entryNames:
        return map(cells, records), schema.columns()
    return _name_entries(name, records, found, table.entryNames, schema)


def _name_entries(
    name: str, records: Iterator[dict[str, Any]], found: Columns, columns: list[str], schema: ListSchema
) -> tuple[Iterator[dict[str, Any]], list[str]]:
    """Give each entry of the one list inside the items a column of its own.

    The column holds the value of the entry: its field called value, the name of its chosen option, or its only field.
    Other fields get columns such as fire.propertyValue.status.
    """
    if len({column.lower() for column in columns} - {"row", "error"}) != len(columns):
        raise ToolError(f"Table {name!r}: entryNames must be different from each other and from 'row' and 'error'.")
    lists = list(found.lists)
    if found.good and len(lists) != 1:
        raise ToolError(
            f"Table {name!r}: leave entryNames out. It is only for items with one list inside, such as property values. "
            f"The lists inside these items: {lists}. Choose columns in the sql."
        )
    if clash := found.names.keys() & set(columns):
        raise ToolError(f"Table {name!r}: the names {sorted(clash)} are already used by the items.")
    fields = [
        field
        for list_name, entry_fields in schema.entries.items()
        if not lists or schema.column(list_name) == lists[0]
        for field in entry_fields
    ]
    # The schema decides, because an optional field can be missing from every entry. A query result has no such schema.
    multiple_fields = len(fields) > 1 or any(found.lists.values())
    # Entries with several fields, of which none is the value, have no column with only their name.
    has_value_column = not multiple_fields or any(map(_is_value, fields))
    defaults = dict.fromkeys(columns) if has_value_column else {}

    def named() -> Iterator[dict[str, Any]]:
        for record in records:
            values = {}
            if record.get("error") is None:
                entries = record.pop(lists[0], None) or []
                if len(entries) != len(columns):
                    raise ToolError(
                        f"Table {name!r}: {lists[0]} has {len(entries)} entries, but {len(columns)} are named."
                    )
                values = _entry_columns(columns, entries, multiple_fields)
            # A column without any value still exists, so a query can use it.
            yield cells(record | defaults | values)

    others = [column for column in schema.columns() if not column.endswith("[]")]
    details = [f"{column}.{field}" for column in columns for field in fields if not _is_value(field)]
    return named(), [*others, *columns, *(details if multiple_fields else ())]


def _is_value(field: str) -> bool:
    # The option of a typed read has its name in one of the last two.
    return field.split(".")[-1].removesuffix("[]") in ("value", "nonLocalizedValue", "displayValue")


def _entry_columns(columns: list[str], entries: list, multiple_fields: bool) -> dict[str, Any]:
    values, problems = {}, []
    for column, entry in zip(columns, entries, strict=True):
        if (error := item_error(entry)) is not None:
            problems.append(f"{column}: {error['message']}")
            continue
        fields = leaves(entry)
        if all(value is None for value in fields.values()):
            problems.append(f"{column}: no value")
        for field, value in fields.items():
            values[f"{column}.{field}" if multiple_fields and not _is_value(field) else column] = value
    return values | {"error": "; ".join(problems) or None}


def describe_columns(columns: list[str]) -> list[str]:
    hidden = len(columns) - _LISTED_COLUMNS
    return columns if hidden <= 0 else [*columns[:_LISTED_COLUMNS], f"… {hidden} more"]


def describe_tables(result: StoredResult) -> dict[str, dict]:
    """The tables a result offers to a query: its lists, by path. An empty one shows the columns it could have."""
    tables = {}
    for field, items in result.data.items():
        if not isinstance(items, StoredList):
            continue
        columns = describe_columns(column_names(items.columns.names)) if items else expected_columns(items.schema)
        tables[field] = {"rows": len(items), "columns": columns}
    return tables


def expected_columns(schema: ListSchema) -> list[str]:
    """The same description before a command runs. Element details differ by type, so thousands become a few groups."""
    columns = column_names(dict.fromkeys(schema.columns()))
    if len(columns) <= _LISTED_COLUMNS:
        return columns
    groups = Counter(column.split(".")[0] for column in columns)
    return list(
        dict.fromkeys(f"{group}.…" if groups[group := column.split(".")[0]] > 10 else column for column in columns)
    )


def list_schemas(output: dict[str, Any], inputs: dict[str, Any], metadata: CommandMetadata) -> dict[str, ListSchema]:
    """The fields of every returned list, from the JSON schemas of a command."""
    schemas = {}
    for part in _alternatives(output, output):
        for field, schema in part.get("properties", {}).items():
            for items in (option["items"] for option in _alternatives(schema, output) if "items" in option):
                sent = {}
                if field in metadata.lists_by_input:
                    parameters = _alternatives(inputs["properties"]["params"], inputs)
                    lists = [option["properties"].get(metadata.positional.input_field, {}) for option in parameters]
                    sent = _schema_fields([item["items"] for item in lists if "items" in item], inputs)
                returned = {
                    name: entries
                    for name, entries in _schema_fields([items], output).items()
                    if name.split(".")[0] != "error"
                }
                schemas[field] = ListSchema(
                    sent,
                    tuple(returned),
                    {name: tuple(_entry_fields(entries, output)) for name, entries in returned.items() if entries},
                )
    return schemas


def _entry_fields(entries: list[dict], document: dict[str, Any]) -> dict:
    options = chain.from_iterable(_alternatives(schema, document) for schema in entries)
    return _schema_fields([option for option in options if "error" not in option.get("properties", {})], document)


def _alternatives(schema: dict[str, Any], document: dict[str, Any]) -> list[dict[str, Any]]:
    if "$ref" in schema:
        return _alternatives(document["$defs"][schema["$ref"].rsplit("/", 1)[-1]], document)
    options = schema.get("anyOf") or schema.get("oneOf")
    return [part for option in options for part in _alternatives(option, document)] if options else [schema]


def _schema_fields(schemas: list[dict], document: dict[str, Any], prefix: str = "", parents: tuple = ()) -> dict:
    """Dotted names, each with the schemas of its entries if it is a list."""
    fields: dict[str, list[dict]] = {}
    for option in chain.from_iterable(_alternatives(schema, document) for schema in schemas):
        if option.get("type") == "null":
            continue
        if option.get("properties") and not any(option is parent for parent in parents):
            for key, child in option["properties"].items():
                name = f"{prefix}.{key}" if prefix else key
                fields |= _schema_fields([child], document, name, (*parents, option))
        elif option.get("type") == "array":
            fields.setdefault(f"{prefix or 'value'}[]", []).append(option.get("items", {}))
        else:
            fields.setdefault(prefix or "value", [])
    return fields


def _only_list(name: str, result: StoredResult) -> list[str]:
    lists = [field for field, value in result.data.items() if is_sequence(value)]
    if len(lists) > 1:
        raise ToolError(f"Table {name!r}: the result has several lists. Give the path of one: {lists}.")
    return lists


# From query rows to items.


def item_builder(names: list[str]) -> Callable[[tuple], Any]:
    """The reverse of flatten, for rows with these columns. A single column named value or value[] gives plain items."""
    if len(set(names)) != len(names):
        raise ToolError(f"The query returns two columns with the same name. Rename one with 'as': {names}.")
    if names == ["value"]:
        return lambda row: row[0]
    if names == ["value[]"]:
        return lambda row: _parse_list("value[]", row[0])
    fields = {name: _field_path(name) for name in names}
    paths = set(fields.values())
    if len(paths) != len(names):
        raise ToolError(f"A column name is used both with and without []: {names}.")
    for name, path in fields.items():
        # A value has no room for fields inside it, so next to fire, a column fire.status keeps its whole name.
        if any(path[:end] in paths for end in range(1, len(path))):
            fields[name] = (name,)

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


def _parse_list(name: str, value: Any) -> list | None:
    if value is None:
        return None
    try:
        parsed = json.loads(value)
    except (TypeError, ValueError):
        parsed = None
    # The JSON text null is refused too. As a value it would pass for one that was left out on purpose.
    if not isinstance(parsed, list):
        raise ToolError(f"Column {name!r} must hold a list as JSON, because its name ends in [].")
    return parsed
