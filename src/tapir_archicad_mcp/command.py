"""One Archicad command: what to call, which models and schemas it has, and what its metadata promises."""

from collections.abc import Callable
from dataclasses import dataclass
from functools import cache, cached_property
from itertools import chain
from types import UnionType
from typing import Any, Union

from pydantic import BaseModel, TypeAdapter
from pydantic.json_schema import GenerateJsonSchema

from tapir_archicad_mcp.results.contracts import CommandMetadata, Positional
from tapir_archicad_mcp.results.model import ListSchema

ModelOrUnion = type | UnionType | type(Union) | None


@dataclass(frozen=True)
class Command:
    """Everything the server knows about a command. The schemas are built when somebody first asks for them, because
    building all of them would slow down the start."""

    name: str
    arguments_model: type[BaseModel]
    metadata: CommandMetadata
    identity: tuple[str, str] | None = None
    params_model: ModelOrUnion = None
    output_model: ModelOrUnion = None
    image_field: str | tuple[str, ...] | None = None
    image_list_field: str | tuple[str, ...] | None = None
    # Only for a command that is more than one Archicad command. All others are posted by their identity.
    handler: Callable | None = None

    @property
    def input_schema(self) -> dict[str, Any]:
        return _input_schema(self.arguments_model)

    @property
    def output_schema(self) -> dict[str, Any]:
        return _output_schema(self.output_model, self.metadata.positional)

    @cached_property
    def list_schemas(self) -> dict[str, ListSchema]:
        """The fields of every returned list."""
        return _list_schemas(self.output_schema, self.input_schema, self.metadata)


# The JSON schemas of the models.


class CompactJsonSchema(GenerateJsonSchema):
    """Leave out what an agent does not need: titles that repeat a name, and the null of a field it can omit."""

    def field_title_should_be_set(self, schema) -> bool:
        return False

    def model_schema(self, schema) -> dict[str, Any]:
        return self._untitled(super().model_schema(schema))

    def enum_schema(self, schema) -> dict[str, Any]:
        return self._untitled(super().enum_schema(schema))

    def default_schema(self, schema) -> dict[str, Any]:
        inner = schema["schema"]
        if inner["type"] == "nullable" and schema.get("default", ...) is None:
            return self.generate_inner(inner["schema"])
        return super().default_schema(schema)

    @staticmethod
    def _untitled(json_schema: dict[str, Any]) -> dict[str, Any]:
        json_schema.pop("title", None)
        return json_schema


@cache
def _input_schema(model: type[BaseModel]) -> dict[str, Any]:
    # Keyed by model: menu identifiers share just two argument models.
    return model.model_json_schema(schema_generator=CompactJsonSchema)


@cache
def _output_schema(output_model: ModelOrUnion, contract: Positional | None) -> dict[str, Any]:
    # Upstream wire serializers are annotated Any. Their validation schemas
    # describe the actual raw JSON fields that Archicad returns.
    schema = (
        TypeAdapter(output_model).json_schema(schema_generator=CompactJsonSchema)
        if output_model
        else {
            "type": "object",
            "description": "Command result. The upstream release does not supply a more specific result model.",
        }
    )
    if contract:
        # A field selection (e.g. GetDetailsOfElements fields) returns these items without their required keys.
        for partial in contract.partial_output_types:
            schema["$defs"][partial].pop("required", None)
    return schema


# The fields of the returned lists, read from these schemas.


def _list_schemas(output: dict[str, Any], inputs: dict[str, Any], metadata: CommandMetadata) -> dict[str, ListSchema]:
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
