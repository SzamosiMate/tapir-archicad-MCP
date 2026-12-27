import logging
from collections.abc import Callable
from typing import Any

from mcp.server.mcpserver.exceptions import ToolError
from multiconn_archicad.constants import DEFAULT_PORT_RANGE
from pydantic import BaseModel, ConfigDict, Field, create_model

from tapir_archicad_mcp.command import Command, ModelOrUnion
from tapir_archicad_mcp.command_metadata import COMMAND_METADATA
from tapir_archicad_mcp.results.contracts import CommandMetadata, Presentation

log = logging.getLogger(__name__)


# For ad hoc registrations without a reviewed identity, such as tests.
DEFAULT_METADATA = CommandMetadata(Presentation.SIZE_BASED)


TOOL_CALLABLE_REGISTRY: dict[str, Command] = {}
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
    handler: Callable | None = None,
    *,
    name: str,
    title: str,
    description: str,
    params_model: ModelOrUnion = None,
    output_model: ModelOrUnion = None,
    metadata: CommandMetadata | None = None,
    identity: tuple[str, str] | None = None,
    image_field: str | tuple[str, ...] | None = None,
    image_list_field: str | tuple[str, ...] | None = None,
):
    """
    Orchestrates the registration of a tool, populating both the internal
    command registry and the searchable discovery catalog.

    A command without a handler is posted to Archicad under its identity.
    """
    if handler is None and identity is None:
        raise ValueError(f"Tool {name} needs a handler or an identity.")
    if name in TOOL_CALLABLE_REGISTRY:
        log.warning(f"Tool {name} already registered. Overwriting.")

    if identity is not None:
        metadata = COMMAND_METADATA[identity]
    arguments_model = _build_tool_arguments_model(name, params_model)
    TOOL_CALLABLE_REGISTRY[name] = Command(
        name=name,
        params_model=params_model,
        arguments_model=arguments_model,
        output_model=output_model,
        metadata=metadata or DEFAULT_METADATA,
        identity=identity,
        image_field=image_field,
        image_list_field=image_list_field,
        handler=handler,
    )

    TOOL_DISCOVERY_CATALOG[name] = {
        "name": name,
        "title": title,
        "description": description,
    }
    log.debug(f"Registered tool: {name}")


def get_command(name: str) -> Command:
    """Resolve static registrations and instance-specific menu identifiers."""
    if name in TOOL_CALLABLE_REGISTRY:
        return TOOL_CALLABLE_REGISTRY[name]
    if name.startswith("menu_"):
        # Generated modules import the registry before custom tools are initialized.
        from tapir_archicad_mcp.tools.custom.menu import menu_command

        return menu_command(name)
    raise ToolError(f"Tool '{name}' not found in registry.")
