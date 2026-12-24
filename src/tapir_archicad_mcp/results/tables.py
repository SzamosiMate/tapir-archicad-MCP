"""Turn retained results into flat table rows, and query rows back into nested items."""

import json
import re
from collections import Counter
from collections.abc import Callable, Mapping
from itertools import chain
from typing import Any

from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from tapir_archicad_mcp.results.contracts import Positional
from tapir_archicad_mcp.results.model import Gap, ListSchema, StoredResult, as_argument, is_sequence, item_error
from tapir_archicad_mcp.results.references import Path, ResultReference, select

# Archicad's fixed, language-independent text for a property without a value.
UNDEFINED = "<Undefined>"
_LISTED_COLUMNS = 100
# Only plain field names nest. The name of an unnamed expression, such as max(w.fire), stays as it is.
_NESTED_NAME = re.compile(r"[^\W\d]\w*(\.[^\W\d]\w*)*(\[\])?")


class Table(ResultReference):
    """One table of a query: a list inside a retained result."""

    path: Path = Field(default_factory=list, description="Path of the list. Omit it when the result has only one.")
    columns: list[str] | None = Field(
        None,
        description="Your own names for the entries of the list inside each item, for a property read one name per "
        "property, in the order they were read. Each entry then gets a column instead of the column ending in [].",
    )


# From stored items to table rows.


def flatten(item: Any, prefix: str = "") -> dict[str, Any]:
    """Nested fields become dotted names; lists become JSON text in a column ending in []."""
    if isinstance(item, Mapping):
        parts = (flatten(value, f"{prefix}.{key}" if prefix else key).items() for key, value in item.items())
        return dict(chain.from_iterable(parts))
    if is_sequence(item):
        return {f"{prefix or 'value'}[]": json.dumps(_without_undefined(item), ensure_ascii=False)}
    return {prefix or "value": _without_undefined(item)}


def _without_undefined(item: Any) -> Any:
    if isinstance(item, Mapping):
        return {key: _without_undefined(value) for key, value in item.items()}
    if is_sequence(item):
        return [_without_undefined(value) for value in item]
    return None if item == UNDEFINED else item


def table_rows(name: str, table: Table, result: StoredResult) -> tuple[list[dict[str, Any]], list[str]]:
    """One record per item: the input that was sent, the fields of its result, and its error. Also returns the columns
    the table can have, so a query can use one that has no value this time."""
    path = table.path or _only_list(name, result)
    records = _rows(result, path)
    schema = _list_schema(result, path)
    if table.columns is None:
        return records, schema.columns()
    return _name_entries(name, records, table.columns, schema)


def _list_schema(result: StoredResult, path: list) -> ListSchema:
    return (result.schemas.get(path[0]) if len(path) == 1 else None) or ListSchema()


def _rows(result: StoredResult, path: list) -> list[dict[str, Any]]:
    schema = _list_schema(result, path)
    batch = result.batches.get(path[0]) if len(path) == 1 else None
    if batch is None:
        value = as_argument(select(result.data, path))
        return [_record(None, item, schema) for item in (value if is_sequence(value) else [value])]
    items = result.data[path[0]]
    if batch.inputs is items:
        # The rows of an earlier query are their own inputs.
        return [flatten(item) for item in items]
    inputs = batch.inputs or (None,) * len(items)
    return [_record(*pair, schema) for pair in zip(inputs, items, strict=True)]


def _record(sent: Any, item: Any, schema: ListSchema) -> dict[str, Any]:
    record = flatten(sent) if sent is not None else {}
    if isinstance(item, Gap):
        return record | {"error": "not sent"}
    error = item_error(item)
    if error is not None:
        item = {key: value for key, value in item.items() if key != "error"}
    record |= {schema.column(field): value for field, value in flatten(as_argument(item)).items()}
    return record if error is None else record | {"error": error["message"]}


def _name_entries(
    name: str, records: list[dict[str, Any]], columns: list[str], schema: ListSchema
) -> tuple[list[dict[str, Any]], list[str]]:
    """Give each entry of the one list inside the items a column of its own."""
    if len({column.lower() for column in columns} - {"row", "error"}) != len(columns):
        raise ToolError(f"Table {name!r}: columns must be different from each other and from 'row' and 'error'.")
    good = [record for record in records if record.get("error") is None]
    lists = list(dict.fromkeys(field for record in good for field in record if field.endswith("[]")))
    if good and len(lists) != 1:
        raise ToolError(f"Table {name!r}: columns name the entries of one list inside each item. Lists here: {lists}.")
    if clash := {field for record in records for field in record} & set(columns):
        raise ToolError(f"Table {name!r}: the column names {sorted(clash)} are already used by the items.")
    parsed = [json.loads(record.pop(lists[0], None) or "[]") for record in good]
    for entries in parsed:
        if len(entries) != len(columns):
            raise ToolError(f"Table {name!r}: {lists[0]} has {len(entries)} entries, but {len(columns)} are named.")
    # Entries with a single field are plain columns. If any entry has more, all of them become groups.
    grouped = any(item_error(entry) is None and len(flatten(entry)) > 1 for entries in parsed for entry in entries)
    for record, entries in zip(good, parsed, strict=True):
        record |= _entry_columns(columns, entries, grouped)
    # A column without any value still exists, so a query can use it.
    found = {field for record in records for field in record}
    empty = [column for column in columns if not any(f"{field}.".startswith(f"{column}.") for field in found)]
    fields = [
        f"{column}.{field}"
        for column in columns
        if grouped or column in empty
        for name, entry_fields in schema.entries.items()
        if not lists or schema.column(name) == lists[0]
        for field in entry_fields
    ]
    others = [column for column in schema.columns() if not column.endswith("[]")]
    return [dict.fromkeys(empty) | record for record in records], [*others, *empty, *fields]


def _entry_columns(columns: list[str], entries: list, grouped: bool) -> dict[str, Any]:
    values, problems = {}, []
    for column, entry in zip(columns, entries, strict=True):
        if (error := item_error(entry)) is not None:
            problems.append(f"{column}: {error['message']}")
            continue
        fields = flatten(entry)
        if grouped and fields:
            values |= {f"{column}.{field}": value for field, value in fields.items()}
        elif (value := next(iter(fields.values()), None)) is None:
            problems.append(f"{column}: no value")
        else:
            values[column] = value
    return values | {"error": "; ".join(problems) or None}


def column_names(records: list[dict[str, Any]]) -> list[str]:
    """Every table has its own row and error, so a field that is called row is renamed."""
    fields = dict.fromkeys(key for record in records for key in record if key != "error")
    return ["row", *("result.row" if field == "row" else field for field in fields), "error"]


def describe_columns(columns: list[str]) -> list[str]:
    hidden = len(columns) - _LISTED_COLUMNS
    return columns if hidden <= 0 else [*columns[:_LISTED_COLUMNS], f"… {hidden} more"]


def describe_tables(result: StoredResult) -> dict[str, dict]:
    """The tables a result offers to a query: its lists, by path. An empty one shows the columns it could have."""
    tables = {}
    for field, items in result.data.items():
        if not is_sequence(items):
            continue
        columns = describe_columns(column_names(_rows(result, [field])))
        if not items and field in result.schemas:
            columns = expected_columns(result.schemas[field])
        tables[field] = {"rows": len(items), "columns": columns}
    return tables


def expected_columns(schema: ListSchema) -> list[str]:
    """The same description before a command runs. Element details differ by type, so thousands become a few groups."""
    columns = column_names([dict.fromkeys(schema.columns())])
    if len(columns) <= _LISTED_COLUMNS:
        return columns
    groups = Counter(column.split(".")[0] for column in columns)
    return list(
        dict.fromkeys(f"{group}.…" if groups[group := column.split(".")[0]] > 10 else column for column in columns)
    )


def list_schemas(output: dict[str, Any], inputs: dict[str, Any], contract: Positional | None) -> dict[str, ListSchema]:
    """The fields of every returned list, from the JSON schemas of a command."""
    schemas = {}
    for part in _alternatives(output, output):
        for field, schema in part.get("properties", {}).items():
            for items in (option["items"] for option in _alternatives(schema, output) if "items" in option):
                sent = {}
                if contract is not None and field == contract.output_field:
                    parameters = _alternatives(inputs["properties"]["params"], inputs)
                    lists = [option["properties"].get(contract.input_field, {}) for option in parameters]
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
