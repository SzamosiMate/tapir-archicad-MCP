import logging
from collections.abc import Callable
from functools import cache
from types import UnionType
from typing import Any, Union

from mcp.server.mcpserver.exceptions import ToolError
from multiconn_archicad.constants import DEFAULT_PORT_RANGE
from pydantic import BaseModel, ConfigDict, Field, create_model

log = logging.getLogger(__name__)


ModelOrUnion = type | UnionType | type(Union) | None


class ToolRegistryEntry(BaseModel):
    """Internal metadata for tool dispatch."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    callable: Callable
    params_model: ModelOrUnion = None
    arguments_model: type[BaseModel]
    pagination_field: str | None = None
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


def _build_tool_arguments_model(name: str, params_model: ModelOrUnion, pagination_field: str | None) -> type[BaseModel]:
    """Build the runtime and discovery model for one command's arguments envelope."""
    fields: dict[str, tuple[Any, Any]] = {}
    if params_model:
        fields["params"] = (params_model, Field(...))

    if pagination_field is not None:
        fields["page_token"] = (
            str | None,
            Field(default=None, description="Token for the next page of results (for paginated responses)."),
        )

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
    pagination_field: str | None = None,
    image_field: str | tuple[str, ...] | None = None,
    image_list_field: str | tuple[str, ...] | None = None,
):
    """
    Orchestrates the registration of a tool, populating both the internal
    callable registry and the searchable discovery catalog.
    """
    if name in TOOL_CALLABLE_REGISTRY:
        log.warning(f"Tool {name} already registered. Overwriting.")

    arguments_model = _build_tool_arguments_model(name, params_model, pagination_field)
    TOOL_CALLABLE_REGISTRY[name] = ToolRegistryEntry(
        callable=func,
        params_model=params_model,
        arguments_model=arguments_model,
        pagination_field=pagination_field,
        image_field=image_field,
        image_list_field=image_list_field,
    )

    TOOL_DISCOVERY_CATALOG[name] = {
        "name": name,
        "title": title,
        "description": description,
    }
    log.debug(f"Registered tool: {name}")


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
    # Menu identifiers share just two argument models.
    return model.model_json_schema()


def get_tool_entry(name: str) -> ToolRegistryEntry:
    """Resolve static registrations and instance-specific menu identifiers."""
    if name in TOOL_CALLABLE_REGISTRY:
        return TOOL_CALLABLE_REGISTRY[name]
    if name.startswith("menu_"):
        # Generated modules import the registry before custom tools are initialized.
        from tapir_archicad_mcp.tools.custom.menu import menu_tool_entry

        return menu_tool_entry(name)
    raise ToolError(f"Tool '{name}' not found in registry.")
