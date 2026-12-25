import pytest
from mcp.server.mcpserver.exceptions import ToolError
from multiconn_archicad.errors import APIConnectionError
from payloads import archicad_call_tool

from tapir_archicad_mcp.context import multi_conn_instance
from tapir_archicad_mcp.tools.custom import command_discovery
from tapir_archicad_mcp.tools.custom.command_discovery import archicad_list_commands
from tapir_archicad_mcp.tools.custom.functions import archicad_get_command_schema
from tapir_archicad_mcp.tools.tool_registry import get_command


def item(number, text, *, checked=False, dialog=False, developer=0):
    return {
        "appCommandId": {"commandId": number, "developerId": developer, "productId": 0},
        "text": text,
        "category": "06 Document",
        "isChecked": checked,
        "isEnabled": False,
        "opensDialog": dialog,
    }


def serve(fake, *items):
    fake.on_tapir_command("GetAppCommands", {"appCommands": list(items)})
    fake.on_tapir_command("ExecuteAppCommand", {"success": True})


def test_shared_ranking_prefers_exact_names_then_fewer_extra_words(fake_archicad, monkeypatch):
    monkeypatch.setattr(
        command_discovery,
        "TOOL_DISCOVERY_CATALOG",
        {
            "label_elements": {"description": "Place labels"},
            "elements_label": {"description": "Place labels"},
            "all_label_elements": {"description": "Place labels"},
        },
    )
    serve(fake_archicad, item(1, "Label Elements"), item(2, "All Label Elements"))
    page = archicad_list_commands(port=fake_archicad.port, keywords=["label elements"]).result
    assert {hit.name for hit in page.matches[:2]} == {"label_elements", "menu_1"}
    assert page.matches[2].name == "elements_label"
    assert {hit.name for hit in page.matches[3:]} == {"all_label_elements", "menu_2"}


def test_switching_ports_without_hits_still_snapshots_the_new_port(fake_archicad):
    second = type(fake_archicad)(19724)
    multi_conn_instance.get().open_port_headers[second.port] = second
    serve(fake_archicad, item(1, "Original"))
    serve(second, item(2, "Replacement"))
    first = archicad_list_commands(port=fake_archicad.port, keywords=["Original"]).result
    empty = archicad_list_commands(port=second.port, keywords=["zznomatch"], query_id=first.query_id).result
    assert not empty.matches and empty.query_id != first.query_id
    follow = archicad_list_commands(keywords=["Replacement"], query_id=empty.query_id).result
    assert follow.matches[0].name == "menu_2"
    assert not any(
        hit.name.startswith("menu_")
        for hit in archicad_list_commands(keywords=["Replacement"], query_id=first.query_id).result.matches
    )


def test_menu_scope_and_lazy_read(fake_archicad):
    fake = fake_archicad
    serve(fake, item(1311, "Label Selected Elements"), item(10, "Label...", dialog=True))
    assert "app_get_app_commands" not in archicad_list_commands(groups=["app"]).result.names
    archicad_list_commands(groups=["elements"], port=fake.port)
    with pytest.raises(ToolError, match="explicit port"):
        archicad_list_commands(groups=["elements", " MENU "])
    with pytest.raises(ToolError, match="not an active"):
        archicad_list_commands(port=19724)
    assert not fake.calls
    page = archicad_list_commands(port=fake.port, keywords=["label every selected element"]).result
    assert any(hit.name == "elements_create_labels" for hit in page.matches)
    hits = [hit for hit in page.matches if hit.name.startswith("menu_")]
    assert len(hits) == 1
    assert hits[0].name == "menu_1311" and "Label Selected Elements" in hits[0].description
    with pytest.raises(ToolError, match="explicit port"):
        archicad_list_commands(groups=["menu"], query_id=page.query_id)
    browse = archicad_list_commands(groups=["menu"], port=fake.port).result
    assert browse.names == "menu_1311 | 06 Document | Label Selected Elements"
    assert fake.calls == [("GetAppCommands", {})]


def test_connection_and_continuation_scope(fake_archicad):
    fake = fake_archicad
    headers = multi_conn_instance.get().open_port_headers
    second = headers[19724] = type(fake)(19724)
    for instance in [fake, second]:
        serve(instance, item(1311, "Label Selected Elements"), item(7937, "Guide Lines"))
    first = archicad_list_commands(groups=["menu"], port=fake.port).result
    follow = archicad_list_commands(keywords=["guide lines"], query_id=first.query_id).result
    assert follow.matches[0].name == "menu_7937"
    assert "desiredChecked" in follow.matches[0].description
    other = archicad_list_commands(port=19724, keywords=["guide lines"], query_id=follow.query_id).result
    assert other.matches[0].name == "menu_7937"
    replacement = headers[fake.port] = type(fake)()
    serve(replacement, item(7937, "Guide Lines"))
    again = archicad_list_commands(port=fake.port, keywords=["guide lines"], query_id=other.query_id).result
    assert again.matches[0].name == "menu_7937"
    assert len(replacement.calls) == len(second.calls) == len(fake.calls) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("desired", [True, False])
@pytest.mark.parametrize(
    ("number", "label", "query"),
    [
        (7937, "Guide Lines", "Guide Lines"),
        (18976, "Show/Hide Distance Guides (Experimental)", "Distance Guides"),
        (18976, "Távolságjelzők", "Distance Guides"),
    ],
)
async def test_toggle_uses_current_state_and_full_id(fake_archicad, desired, number, label, query):
    fake = fake_archicad
    serve(fake, item(number, label, checked=not desired))
    hit = archicad_list_commands(port=fake.port, keywords=[query]).result.matches[0]
    assert "desiredChecked" in hit.description
    assert hit.name == f"menu_{number}"
    key = item(number, label)["appCommandId"]
    assert "desiredChecked" in str(archicad_get_command_schema(hit.name).input_schema)
    args = {"port": fake.port, "params": {"desiredChecked": desired}}
    serve(fake, item(number, label, developer=99, checked=not desired), item(number, label, checked=desired))
    result = await archicad_call_tool(hit.name, args)
    assert result == {"success": True, "changed": False, "isChecked": desired}
    assert fake.calls == [("GetAppCommands", {})] * 2
    serve(fake, item(number, label, checked=not desired))
    assert await archicad_call_tool(hit.name, args) == {"success": True}
    assert fake.calls[-2:] == [
        ("GetAppCommands", {}),
        ("ExecuteAppCommand", {"appCommandId": key, "text": label}),
    ]


@pytest.mark.asyncio
async def test_action_and_toggle_validation(fake_archicad):
    fake = fake_archicad
    serve(fake, item(769, "Undo Draw Wall"))
    for name, args in [
        ("menu_7937", {}),
        ("menu_7937", {"params": {"desiredChecked": "false"}}),
        ("menu_769", {"params": {"desiredChecked": False}}),
        ("menu_769", {"params": {"appCommandId": item(1, "Other")["appCommandId"]}}),
    ]:
        with pytest.raises(ToolError):
            await archicad_call_tool(name, {"port": fake.port, **args})
    assert not fake.calls
    page = archicad_list_commands(port=fake.port, keywords=["Undo"]).result
    assert "Draw Wall" not in page.matches[0].description
    assert page.matches[0].name == "menu_769"
    await archicad_call_tool("menu_769", {"port": fake.port, "params": {"text": "Undo Draw Wall"}})
    assert fake.calls[-1] == (
        "ExecuteAppCommand",
        {"appCommandId": item(769, "Undo")["appCommandId"], "text": "Undo Draw Wall"},
    )


@pytest.mark.asyncio
async def test_a_renamed_menu_item_is_not_run(fake_archicad):
    serve(fake_archicad, item(7937, "Guide Lines"))
    params = {"desiredChecked": True, "text": "Hide Guide Lines"}
    with pytest.raises(ToolError, match="missing or renamed"):
        await archicad_call_tool("menu_7937", {"port": fake_archicad.port, "params": params})
    assert {command for command, _ in fake_archicad.calls} == {"GetAppCommands"}


def test_a_menu_that_cannot_be_read_says_why(fake_archicad):
    fake_archicad.on_tapir_command("GetAppCommands", {})
    with pytest.raises(ToolError, match="Tapir 3.0.0 or later"):
        archicad_list_commands(port=fake_archicad.port, groups=["menu"])

    def closed(**_):
        raise APIConnectionError("Connection lost")

    fake_archicad.core.post_tapir_command = closed
    with pytest.raises(ToolError, match="Cannot load the menu on port 19723: .*Connection lost"):
        archicad_list_commands(port=fake_archicad.port, groups=["menu"])


def test_menu_schemas_are_shared_and_offline():
    action = archicad_get_command_schema("menu_1311")
    assert action.name == "menu_1311"
    assert action.input_schema["required"] == ["port"]
    assert "appCommandId" not in str(action.input_schema)
    assert get_command("menu_1311").arguments_model is get_command("menu_7937_1_2").arguments_model
    toggle = archicad_get_command_schema("menu_7937").input_schema
    assert set(toggle["required"]) == {"port", "params"}
    assert toggle["$defs"]["ToggleParameters"]["required"] == ["desiredChecked"]
    for name in ["menu_01", "menu_7937_0_0", "menu_7937_4", "menu_foo", "app_execute_app_command"]:
        with pytest.raises(ToolError):
            archicad_get_command_schema(name)


@pytest.mark.asyncio
async def test_addon_and_builtin_with_same_number_have_distinct_ids(fake_archicad):
    fake = fake_archicad
    addon = item(7937, "Guide Lines", developer=99)
    addon["appCommandId"]["productId"] = 543
    serve(fake, item(7937, "Guide Lines"), addon)
    page = archicad_list_commands(port=fake.port, keywords=["Guide Lines"], groups=["menu"]).result
    assert {hit.name for hit in page.matches} == {"menu_7937", "menu_7937_99_543"}
    exact = archicad_list_commands(port=fake.port, keywords=["menu_7937_99_543"]).result
    assert exact.exact_matches[0].commands == ["menu_7937_99_543"]
    await archicad_call_tool("menu_7937_99_543", {"port": fake.port})
    assert fake.calls[-1] == ("ExecuteAppCommand", {"appCommandId": addon["appCommandId"]})


@pytest.mark.asyncio
async def test_execution_checks_target_connection_and_dialog_filter(fake_archicad):
    fake = fake_archicad
    serve(fake, item(1311, "Label Selected Elements"))
    hit = archicad_list_commands(port=fake.port, keywords=["Label Selected Elements"]).result.matches[0]
    second = type(fake)(19724)
    multi_conn_instance.get().open_port_headers[second.port] = second
    serve(second, item(1311, "Label...", dialog=True))
    for name in [hit.name, "menu_8888"]:
        with pytest.raises(ToolError, match="unavailable"):
            await archicad_call_tool(name, {"port": second.port})
    assert second.calls == [("GetAppCommands", {})]


def test_duplicate_menu_titles_use_category_and_keep_identifiers_out_of_search(fake_archicad):
    serve(
        fake_archicad,
        {**item(1025, "Undo"), "category": "03 Edit Text"},
        {**item(769, "Undo Draw Wall"), "category": "02 Edit"},
    )
    args = {"port": fake_archicad.port, "groups": ["menu"]}
    hits = archicad_list_commands(**args, keywords=["Undo"]).result.matches
    assert [hit.name for hit in hits] == ["menu_769", "menu_1025"]
    assert not archicad_list_commands(**args, keywords=["769"]).result.matches
    assert archicad_list_commands(**args, keywords=["menu_769"]).result.exact_matches[0].commands == ["menu_769"]


@pytest.mark.asyncio
async def test_localized_menu_uses_english_discovery_and_native_execution(fake_archicad):
    fake = fake_archicad
    local = {**item(7937, "Szerkesztővonalak"), "category": "04 Nézet"}
    serve(
        fake, local, item(7937, "Egyedi", developer=11), item(999999, "Új parancs"), item(1311, "Címke...", dialog=True)
    )
    args = {"port": fake.port, "groups": ["menu"]}
    page = archicad_list_commands(**args, keywords=["Guide Lines"]).result
    assert page.matches[0].name == "menu_7937"
    assert page.matches[0].description.startswith("Guide Lines (04 View)")
    assert not archicad_list_commands(**args, keywords=[local["text"]]).result.matches
    assert archicad_list_commands(**args, keywords=["Egyedi"]).result.matches[0].name == "menu_7937_11_0"
    browse = archicad_list_commands(**args).result.names
    assert "menu_7937 | 04 View | Guide Lines" in browse
    assert "menu_7937_11_0 | 06 Document | Egyedi" in browse
    assert "menu_999999 | 06 Document | Új parancs" in browse
    assert "menu_1311" not in browse
    await archicad_call_tool("menu_7937", {"port": fake.port, "params": {"desiredChecked": True}})
    assert fake.calls[-1] == ("ExecuteAppCommand", {"appCommandId": local["appCommandId"], "text": local["text"]})


@pytest.mark.parametrize(
    ("version", "settings", "reset"),
    [(25, "System Settings", "Reset"), (26, "System Settings", "Reset All"), (30, "Railing Settings", "Reset")],
)
def test_version_specific_menu_titles(fake_archicad, version, settings, reset):
    fake_archicad.product_info = fake_archicad.product_info.model_copy(update={"version": version})
    serve(fake_archicad, item(26630, "Beállítások"), item(9731, "Visszaállítás"), item(26630, "Plugin", developer=99))
    names = archicad_list_commands(port=fake_archicad.port, groups=["menu"]).result.names
    assert f"menu_26630 | 19 Curtain Wall | {settings}" in names
    assert f"menu_9731 | 05 Design | {reset}" in names
    assert "Plugin" in names
