import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cache
from importlib import import_module
from types import UnionType
from typing import Any, Union

from mcp.server.mcpserver.exceptions import ToolError
from multiconn_archicad.constants import DEFAULT_PORT_RANGE
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, create_model
from pydantic.json_schema import GenerateJsonSchema

from tapir_archicad_mcp.command_metadata import COMMAND_METADATA
from tapir_archicad_mcp.results.contracts import CommandMetadata, Positional, Presentation
from tapir_archicad_mcp.results.tables import expected_tables

log = logging.getLogger(__name__)


ModelOrUnion = type | UnionType | type(Union) | None


# For ad hoc registrations without a reviewed identity, such as tests.
DEFAULT_METADATA = CommandMetadata(Presentation.SIZE_BASED)


@dataclass(frozen=True)
class ToolRegistryEntry:
    """Internal metadata for tool dispatch."""

    callable: Callable
    arguments_model: type[BaseModel]
    metadata: CommandMetadata
    identity: tuple[str, str] | None = None
    params_model: ModelOrUnion = None
    output_model: ModelOrUnion = None
    error_adapters: dict[str, tuple[TypeAdapter, ...]] = field(default_factory=dict)
    image_field: str | tuple[str, ...] | None = None
    image_list_field: str | tuple[str, ...] | None = None


TOOL_CALLABLE_REGISTRY: dict[str, ToolRegistryEntry] = {}
TOOL_DISCOVERY_CATALOG: dict[str, dict[str, Any]] = {}


class CommandArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")
    port: int = Field(
        ge=DEFAULT_PORT_RANGE.start,
        lt=DEFAULT_PORT_RANGE.stop,
        description="The target Archicad instance port. Find it with 'discovery_list_active_archicads'.",
    )


def _build_tool_arguments_model(name: str, params_model: ModelOrUnion) -> type[BaseModel]:
    """Build the runtime and discovery model for one command's arguments envelope."""
    fields: dict[str, tuple[Any, Any]] = {}
    if params_model:
        fields["params"] = (params_model, Field(...))

    return create_model(
        f"{name.title().replace('_', '')}Arguments",
        __base__=CommandArguments,
        **fields,
    )


def register_tool_for_dispatch(
    func: Callable,
    name: str,
    title: str,
    description: str,
    params_model: ModelOrUnion = None,
    output_model: ModelOrUnion = None,
    metadata: CommandMetadata | None = None,
    identity: tuple[str, str] | None = None,
    error_adapters: dict[str, tuple[TypeAdapter, ...]] | None = None,
    image_field: str | tuple[str, ...] | None = None,
    image_list_field: str | tuple[str, ...] | None = None,
):
    """
    Orchestrates the registration of a tool, populating both the internal
    callable registry and the searchable discovery catalog.
    """
    if name in TOOL_CALLABLE_REGISTRY:
        log.warning(f"Tool {name} already registered. Overwriting.")

    if identity is not None:
        metadata = COMMAND_METADATA[identity]
        fields = {item.field: item.error_types for item in metadata.outcome_lists}
        if positional := metadata.positional:
            fields[positional.output_field] = positional.error_types
        if fields:
            types = import_module(f"multiconn_archicad.models.{identity[0]}.types")
            error_adapters = {
                field: tuple(TypeAdapter(getattr(types, error)) for error in errors) for field, errors in fields.items()
            }
    arguments_model = _build_tool_arguments_model(name, params_model)
    TOOL_CALLABLE_REGISTRY[name] = ToolRegistryEntry(
        callable=func,
        params_model=params_model,
        arguments_model=arguments_model,
        output_model=output_model,
        metadata=metadata or DEFAULT_METADATA,
        identity=identity,
        error_adapters=error_adapters or {},
        image_field=image_field,
        image_list_field=image_list_field,
    )

    TOOL_DISCOVERY_CATALOG[name] = {
        "name": name,
        "title": title,
        "description": description,
    }
    log.debug(f"Registered tool: {name}")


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


def get_tool_input_schema(name: str) -> dict[str, Any]:
    """
    Returns a tool's argument JSON schema, building it on first request.

    The catalog spans hundreds of commands, and generating every schema up
    front costs a measurable slice of server startup while the discovery
    workflow asks for exactly one command's schema at a time; build lazily and
    cache so repeat lookups stay cheap.
    """
    return _input_schema(get_tool_entry(name).arguments_model)


@cache
def _input_schema(model: type[BaseModel]) -> dict[str, Any]:
    # Keyed by model: menu identifiers share just two argument models.
    return model.model_json_schema(schema_generator=CompactJsonSchema)


def get_tool_output_schema(name: str) -> dict[str, Any]:
    entry = get_tool_entry(name)
    return _output_schema(entry.output_model, entry.metadata.positional)


@cache
def _output_schema(output_model: ModelOrUnion, contract: Positional | None) -> dict[str, Any]:
    # Upstream wire serializers are annotated Any. Their validation schemas
    # describe the actual raw JSON fields returned by the wrappers.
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


@cache
def get_expected_tables(name: str) -> dict[str, list[str]]:
    entry = get_tool_entry(name)
    return expected_tables(get_tool_output_schema(name), get_tool_input_schema(name), entry.metadata.positional)


def get_tool_entry(name: str) -> ToolRegistryEntry:
    """Resolve static registrations and instance-specific menu identifiers."""
    if name in TOOL_CALLABLE_REGISTRY:
        return TOOL_CALLABLE_REGISTRY[name]
    if name.startswith("menu_"):
        # Generated modules import the registry before custom tools are initialized.
        from tapir_archicad_mcp.tools.custom.menu import menu_tool_entry

        return menu_tool_entry(name)
    raise ToolError(f"Tool '{name}' not found in registry.")
