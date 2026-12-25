"""Per-connection menu discovery and state-aware menu execution."""

import json
import re
from dataclasses import dataclass
from functools import cache, partial
from importlib.resources import files
from secrets import token_urlsafe

from mcp.server.mcpserver.exceptions import ToolError
from multiconn_archicad import ConnHeader
from multiconn_archicad.constants import DEFAULT_PORT_RANGE
from multiconn_archicad.errors import APIErrorBase
from multiconn_archicad.models.tapir.commands import GetAppCommandsResult
from multiconn_archicad.models.tapir.types import AppCommandId
from pydantic import BaseModel, ConfigDict, Field, StrictBool, ValidationError

from tapir_archicad_mcp.command import Command
from tapir_archicad_mcp.command_metadata import COMMAND_METADATA
from tapir_archicad_mcp.context import get_header
from tapir_archicad_mcp.tools.custom.search_entry import RankedCommand, SearchEntry
from tapir_archicad_mcp.tools.tool_registry import CommandArguments

MENU_IDENTITY = ("custom", "MenuAction")
_MENU_ID = re.compile(r"menu_([0-9]{1,10})(?:_([0-9]{1,10})_([0-9]{1,10}))?")

# An unchecked item can also be a normal action, and a checked one can be a
# radio choice (e.g. Floor Plan). Only classify known built-in binary switches.
_TOGGLES = {
    1283,  # Suspend Groups
    1284,  # Autogroup
    1295,  # Auto Intersection
    1540,  # Construction Grid Display
    1552,  # Element Snap
    1557,  # Ruler
    1560,  # Surface Snap
    1818,  # Editing Plane Display
    2830,  # Statusbar
    5890,  # Toolbox
    5891,  # Coordinates
    5892,  # Control Box
    5893,  # Info Box
    5895,  # Navigator
    5896,  # Navigator Preview
    5897,  # Favorites
    5904,  # Quick Options
    5908,  # Renovation
    7937,  # Guide Lines
    10241,  # Clean Wall & Beam Intersections
    10242,  # Wall & Beam Reference Lines
    10243,  # Roof Pivot Lines
    10245,  # Fill Handles
    10246,  # Textbox Handles
    10247,  # Figure Handles
    10248,  # Spline Handles
    10249,  # True Line Weight
    10250,  # True Fill Appearance
    10252,  # Marker Range
    10254,  # Drawing Frames
    10255,  # Master Items on Layout
    10256,  # Bold Cut Lines
    10257,  # Highlight Source Markers
    10258,  # Trimming Bodies
    10259,  # Hidden Morph Geometry
    10260,  # Dimension Reference Lines
    10261,  # Stair Baselines
    10262,  # Stair Calculated Walking Lines
    10263,  # Railing Reference Lines
    10264,  # Opening Cutting Bodies
    10265,  # Opening Reference Planes
    10266,  # Stair Landing Calculation Guidelines
    16941,  # Snap Points
    16972,  # Snap Guides
    18946,  # Show/Hide Tracker
    18969,  # Relative Coordinates in Tracker
    18976,  # Distance Guides (experimental in AC27)
}


def _is_toggle(key: AppCommandId) -> bool:
    return key.developerId == key.productId == 0 and key.commandId in _TOGGLES


def _identifier(key: AppCommandId) -> str:
    name = f"menu_{key.commandId}"
    if key.developerId or key.productId:
        name += f"_{key.developerId}_{key.productId}"
    return name


class ActionParameters(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str | None = Field(
        None, description="Optional exact live label in the target Archicad language. Omit unless you know that label."
    )


class ToggleParameters(ActionParameters):
    desiredChecked: StrictBool = Field(description="True turns on, false turns off. An existing match skips execution.")


class ActionArguments(CommandArguments):
    params: ActionParameters | None = None


class ToggleArguments(CommandArguments):
    params: ToggleParameters


@dataclass(frozen=True)
class MenuEntry(SearchEntry):
    key: AppCommandId
    connection_id: str

    @property
    def seen_key(self) -> str:
        return f"{self.connection_id}:{self.identifier}"

    @property
    def browse_label(self) -> str:
        return f"{self.identifier} | {self.description} | {self.title}"

    def match(self) -> RankedCommand:
        hint = " Supply desiredChecked (true for on, false for off)." if _is_toggle(self.key) else ""
        return RankedCommand(name=self.identifier, description=f"{self.title} ({self.description}).{hint}")


@dataclass
class _PortMenu:
    core: object
    entries: dict[str, MenuEntry]


_menus: dict[int, _PortMenu] = {}


def _read_commands(core, parameters: dict) -> GetAppCommandsResult:
    response = core.post_tapir_command(command="GetAppCommands", parameters=parameters)
    try:
        return GetAppCommandsResult.model_validate(response)
    except ValidationError as error:
        raise ToolError("Invalid GetAppCommands response. Check that Tapir 3.0.0 or later is installed.") from error


def menu_entries(port: int) -> dict[str, MenuEntry]:
    if port not in DEFAULT_PORT_RANGE:
        raise ToolError(f"Invalid Archicad port {port}.")
    try:
        return _connection_menu(port, get_header(port))
    except APIErrorBase as error:
        raise ToolError(f"Cannot load the menu on port {port}: {error}") from error


@cache
def _english_labels() -> dict[str, dict]:
    return json.loads(files(__package__).joinpath("menu_catalog.json").read_text(encoding="utf-8"))


def _connection_menu(port: int, header: ConnHeader) -> dict[str, MenuEntry]:
    core = header.core
    cached = _menus.get(port)
    if cached is not None and cached.core is core:
        return cached.entries

    connection_id = token_urlsafe(9)
    version = str(getattr(header.product_info, "version", ""))
    entries = {}
    for command in _read_commands(core, {}).appCommands:
        if command.opensDialog:
            continue
        key = command.appCommandId
        builtin = key.developerId == key.productId == 0
        reference = _english_labels().get(str(key.commandId)) if builtin else None
        if reference:
            title = reference.get("overrides", {}).get(version, reference["title"])
            category = reference["category"]
        else:
            title, category = command.text, command.category
        name = _identifier(key)
        entries[name] = MenuEntry(
            identifier=name,
            group="menu",
            title=title,
            description=category,
            key=key,
            connection_id=connection_id,
        )
    _menus[port] = _PortMenu(core, entries)
    return entries


def menu_command(name: str) -> Command:
    """Resolve the argument shape offline. Only the target connection can authorize an ID."""
    match = _MENU_ID.fullmatch(name)
    if match:
        command, developer, product = map(int, match.groups("0"))
        key = AppCommandId(commandId=command, developerId=developer, productId=product)
        if name == _identifier(key):
            toggle = _is_toggle(key)
            return Command(
                name=name,
                callable=partial(execute_menu, name),
                params_model=ToggleParameters if toggle else ActionParameters,
                arguments_model=ToggleArguments if toggle else ActionArguments,
                # Every menu identifier shares one reviewed contract.
                metadata=COMMAND_METADATA[MENU_IDENTITY],
                identity=MENU_IDENTITY,
            )
    raise ToolError(f"Tool '{name}' not found in registry.")


def execute_menu(name: str, conn_header: ConnHeader, params: ActionParameters | None) -> dict:
    core = conn_header.core
    entry = _connection_menu(int(conn_header.port), conn_header).get(name)
    if entry is None:
        raise ToolError(f"Menu action '{name}' is unavailable on this instance. Search its menu again.")
    payload = {"appCommandId": entry.key.model_dump(mode="json")}
    if params and params.text is not None:
        payload["text"] = params.text
    if isinstance(params, ToggleParameters):
        commands = _read_commands(core, {"text": params.text} if params.text else {}).appCommands
        current = next((item for item in commands if item.appCommandId == entry.key), None)
        if current is None or current.opensDialog or (params.text is not None and params.text != current.text):
            raise ToolError("Menu item missing or renamed. Search the menu again.")
        if current.isChecked == params.desiredChecked:
            return {"success": True, "changed": False, "isChecked": current.isChecked}
        payload["text"] = current.text
    return core.post_tapir_command(command="ExecuteAppCommand", parameters=payload)
