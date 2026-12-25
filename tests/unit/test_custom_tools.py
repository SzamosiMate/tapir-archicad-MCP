from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Literal
from unittest.mock import Mock

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from multiconn_archicad import (
    APIResponseError,
    Port,
    ProductInfo,
    SoloProjectID,
    TapirInfo,
    TeamworkCredentials,
    TeamworkProjectID,
    UntitledProjectID,
)
from multiconn_archicad.constants import SUPPORTED_TAPIR_VERSION
from multiconn_archicad.errors import AddOnCommandUnavailable
from payloads import archicad_call_tool
from pydantic import BaseModel

from tapir_archicad_mcp.context import multi_conn_instance
from tapir_archicad_mcp.tools.custom.functions import (
    archicad_get_command_schema,
    list_active_archicads,
)
from tapir_archicad_mcp.tools.tool_registry import get_command, register_tool_for_dispatch

# ============================================================================
# Helpers & Fixtures
# ============================================================================


def make_header(
    project_id=SoloProjectID(projectName="House", projectPath="/p/house.pln"),
    version: str | None = SUPPORTED_TAPIR_VERSION,
    is_installed: bool = True,
    product_info=ProductInfo(version=28, buildNumber=3001, languageCode="INT"),
):
    if is_installed and version:
        tapir = TapirInfo(version=version, is_installed=True)
    else:
        tapir = TapirInfo.not_installed()

    return SimpleNamespace(
        product_info=product_info,
        archicad_id=project_id,
        tapir_info=tapir,
    )


@pytest.fixture
def set_multi_conn():
    def _set(headers: dict[int, Any]) -> None:
        typed = {Port(p): h for p, h in headers.items()}
        mc = SimpleNamespace(
            refresh=SimpleNamespace(all_ports=Mock()),
            connect=SimpleNamespace(all=Mock()),
            open_port_headers=typed,
        )
        multi_conn_instance.set(mc)

    yield _set
    multi_conn_instance.clear()


# ============================================================================
# 1. Command & Schema Discovery Tests
# ============================================================================


def test_command_schemas_describe_the_exact_runtime_envelopes(fake_archicad):
    no_params = archicad_get_command_schema("app_get_add_on_version").input_schema
    with_params = archicad_get_command_schema("elements_create_slabs").input_schema

    assert no_params["additionalProperties"] is False
    assert set(no_params["properties"]) == {"port"}
    assert no_params["required"] == ["port"]
    assert no_params["properties"]["port"]["minimum"] == 19723
    assert no_params["properties"]["port"]["exclusiveMaximum"] == 19744

    assert set(with_params["properties"]) == {"port", "params"}
    assert set(with_params["required"]) == {"port", "params"}


def references(node):
    if isinstance(node, dict):
        if "$ref" in node:
            yield node["$ref"]
        for child in node.values():
            yield from references(child)
    elif isinstance(node, list):
        for child in node:
            yield from references(child)


@pytest.mark.parametrize(
    ("name", "part"),
    [
        ("elements_create_slabs", "input_schema"),
        ("elements_query", "input_schema"),
        # Its items hold items of the same kind.
        ("navigator_get_navigator_item_tree", "output_schema"),
    ],
)
def test_every_reference_in_a_schema_can_be_followed(name, part, fake_archicad):
    schema = getattr(archicad_get_command_schema(name, include_output=True), part)
    found = set(references(schema))
    assert found
    for pointer in found:
        target = schema
        for key in pointer.removeprefix("#/").split("/"):
            target = target[key.replace("~1", "/").replace("~0", "~")]
        assert target


def test_reregistered_command_keeps_discovery_and_runtime_models_in_sync():
    class Params(BaseModel):
        value: int

    def without_params(conn_header) -> None:
        pass

    def with_params(conn_header, params: Params) -> None:
        pass

    name = "test_reregistered_command"
    register_tool_for_dispatch(without_params, name=name, title="Before", description="Before")
    register_tool_for_dispatch(with_params, name=name, title="After", description="After", params_model=Params)

    assert get_command(name).params_model is Params
    discovery_schema = archicad_get_command_schema(name).input_schema

    assert discovery_schema["$defs"].keys() == {"Params"}
    assert set(discovery_schema["required"]) == {"port", "params"}


@pytest.mark.asyncio
async def test_union_parameter_models_validate_and_dispatch(fake_archicad):
    class FirstParams(BaseModel):
        first: int

    class SecondParams(BaseModel):
        second: str

    received: list[FirstParams | SecondParams] = []

    def union_command(conn_header, params: FirstParams | SecondParams) -> None:
        received.append(params)

    name = "test_union_parameter_command"
    register_tool_for_dispatch(
        union_command,
        name=name,
        title="Union",
        description="Union parameters",
        params_model=FirstParams | SecondParams,
    )

    result = await archicad_call_tool(name, {"port": 19723, "params": {"second": "value"}})
    schema = archicad_get_command_schema(name).input_schema

    assert result == {}
    assert isinstance(received[0], SecondParams)
    assert len(schema["properties"]["params"]["anyOf"]) == 2


def test_archicad_get_command_schema_invalid(fake_archicad):
    with pytest.raises(ToolError, match="not found. Please use 'archicad_list_commands'"):
        archicad_get_command_schema("made_up_command_name")


# ============================================================================
# 2. Instance Discovery & Version Checking Tests
# ============================================================================


def test_a_project_opened_later_is_found(set_multi_conn):
    set_multi_conn({})
    multi_conn = multi_conn_instance.get()
    multi_conn.refresh.all_ports = lambda: multi_conn.open_port_headers.update({Port(19723): make_header()})
    assert [instance.port for instance in list_active_archicads().active] == [19723]


def test_empty_instance_discovery(set_multi_conn):
    set_multi_conn({})
    result = list_active_archicads()
    assert result.active == [] and result.unavailable == []


@pytest.mark.parametrize(
    "project_id, expected_type, expected_path",
    [
        (SoloProjectID(projectName="House", projectPath="/p/h.pln"), "solo", "/p/h.pln"),
        (
            TeamworkProjectID(
                projectName="Tower",
                projectPath="P/Tower",
                serverAddress="https://bim.local",
                teamworkCredentials=TeamworkCredentials(username="user"),
            ),
            "teamwork",
            "teamwork://https://bim.local/P/Tower",
        ),
        (UntitledProjectID(), "untitled", None),
    ],
)
def test_healthy_instances_and_project_types(set_multi_conn, project_id, expected_type, expected_path):
    set_multi_conn({19723: make_header(project_id=project_id)})
    result = list_active_archicads()

    assert len(result.active) == 1
    inst = result.active[0]
    assert inst.port == 19723
    assert inst.project_type == expected_type
    assert inst.project_path == expected_path
    assert inst.warning is None


@pytest.mark.parametrize(
    "version, expected_warning_substring",
    [
        ("1.0.0", "older than supported"),
        ("99.0.0", "newer than supported"),
    ],
)
def test_tapir_version_warnings(set_multi_conn, version, expected_warning_substring):
    set_multi_conn({19723: make_header(version=version)})
    result = list_active_archicads()

    assert len(result.active) == 1
    assert result.active[0].warning is not None
    assert expected_warning_substring in result.active[0].warning


def test_missing_tapir_reported(set_multi_conn):
    header = make_header(is_installed=False, version=None)
    set_multi_conn({19724: header})
    result = list_active_archicads()

    assert result.active == []
    assert len(result.unavailable) == 1
    assert result.unavailable[0].reason == "missing_tapir"
    assert "https://github.com/ENZYME-APD/tapir-archicad-automation" in result.unavailable[0].message


def test_broken_instance_does_not_block_healthy_one(set_multi_conn):
    broken = make_header(product_info=APIResponseError(code=5003, message="Modal dialog open."))
    healthy = make_header()
    set_multi_conn({19723: broken, 19724: healthy})

    result = list_active_archicads()
    assert len(result.active) == 1 and result.active[0].port == 19724
    assert len(result.unavailable) == 1 and result.unavailable[0].reason == "unresponsive"
    assert "Modal dialog open." in result.unavailable[0].message


@pytest.mark.asyncio
async def test_call_tool_intercepts_addon_unavailable(set_multi_conn):
    mock_func = Mock(side_effect=AddOnCommandUnavailable("Unknown Add-On command."))
    register_tool_for_dispatch(mock_func, name="test_cmd", title="T", description="D")
    set_multi_conn({19723: make_header()})

    with pytest.raises(ToolError, match="not available in the installed Tapir Add-On"):
        await archicad_call_tool("test_cmd", {"port": 19723})


def test_command_schemas_leave_out_titles_and_the_null_of_optional_fields(fake_archicad):
    class Settings(BaseModel):
        title: str | None = None
        height: float | None
        mode: Literal["a", "b"] = "a"

    def command(conn_header, params: Settings) -> None:
        pass

    register_tool_for_dispatch(command, name="test_compact", title="T", description="D", params_model=Settings)
    schema = archicad_get_command_schema("test_compact").input_schema
    assert schema["$defs"]["Settings"] == {
        "type": "object",
        "properties": {
            "title": {"type": "string"},
            "height": {"anyOf": [{"type": "number"}, {"type": "null"}]},
            "mode": {"type": "string", "enum": ["a", "b"], "default": "a"},
        },
        "required": ["height"],
    }
    # An agent that sends the null anyway is still understood.
    assert Settings.model_validate({"title": None, "height": None}).title is None


def test_command_schemas_name_the_columns_of_the_returned_lists():
    def returns(name):
        return archicad_get_command_schema(name).model_dump().get("returns")

    pair = ["row", "elementId1.guid", "elementId2.guid", "hasBodyCollision", "hasClearenceCollision", "error"]
    assert returns("elements_get_collisions") == {"collisions": pair}
    # A positional result starts with the input that was sent.
    values = ["row", "elementId.guid", "propertyValues[]", "error"]
    assert returns("properties_get_property_values_of_elements") == {"propertyValuesForElements": values}
    # The details of all element types together are only shown as a group.
    details = returns("elements_get_details_of_elements")["detailsOfElements"]
    assert details[:2] == ["row", "elementId.guid"] and {"type", "details.…"} < set(details) and len(details) < 20
    # A returned field with the name of a sent one has a name of its own, here and in every query.
    copies = ["row", "attributeId.guid", "attributeType", "attributeIndex", "newName", "result.attributeId.guid"]
    assert returns("attributes_duplicate_attributes")["attributeIds"] == [*copies, "warnings[]", "error"]
    assert returns("elements_highlight_elements") is None


def test_a_very_large_output_schema_is_replaced_by_advice():
    assert "too large" in archicad_get_command_schema("elements_get_details_of_elements", True).output_schema
    assert isinstance(archicad_get_command_schema("elements_get_collisions", True).output_schema, dict)
