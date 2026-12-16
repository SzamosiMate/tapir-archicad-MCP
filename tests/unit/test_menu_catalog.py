import json
from types import SimpleNamespace

import pytest
from multiconn_archicad import ProductInfo
from multiconn_archicad.models.tapir.types import AppCommand

from scripts import generate_menu_catalog as generator


def command(number, label, *, developer=0, product=0):
    return AppCommand(
        appCommandId={"commandId": number, "developerId": developer, "productId": product},
        text=label,
        category="04 View",
        isEnabled=False,
        isChecked=True,
        opensDialog=False,
    )


def capture(version, *commands, build=3001, language="INT"):
    info = ProductInfo(version=version, buildNumber=build, languageCode=language)
    return generator.capture(info, commands)


def test_incremental_catalog_keeps_older_only_ids_and_prefers_newest_label(tmp_path):
    path = tmp_path / "catalog.json"
    old = capture(27, command(101, "Original"), command(102, "Old only"))
    new = capture(30, command(101, "Replacement"), command(103, "New only"))
    patch = capture(30, command(101, "Updated"), build=4000)
    generator.update(path, [old])
    generator.update(path, [new, patch])
    expected = path.read_bytes()
    generator.update(path, [old, new])
    assert path.read_bytes() == expected
    assert generator.merge({}, [patch, new, old]) == generator.merge({}, [old, new, patch])
    data = json.loads(expected)
    assert data["101"]["title"] == "Updated"
    assert data["101"]["overrides"]["27"] == "Original"
    assert "overrides" not in data["103"]
    assert data["102"]["title"] == "Old only"
    assert data["103"]["title"] == "New only"
    generator.update(path, [capture(31, command(104, "Preview"))], dry_run=True)
    assert path.read_bytes() == expected


def test_only_builtin_english_metadata_is_exported():
    labels = capture(
        28,
        command(3348, "Graphisoft ID: private@example.test"),
        command(769, "Undo private edit"),
        command(771, "Repeat last project action"),
        command(101, "Stable"),
        command(101, "Add-on", developer=99),
        command(103, "Add-on", product=1),
    )
    assert {k: v.title for k, v in labels.items()} == {
        3348: "Graphisoft ID",
        769: "Undo",
        771: "Repeat Last Command",
        101: "Stable",
    }
    assert labels[101].model_dump(exclude_defaults=True) == {
        "title": "Stable",
        "category": "04 View",
        "version": 28,
        "build": 3001,
    }
    with pytest.raises(ValueError, match="Expected INT"):
        capture(29, command(101, "Lokalizált"), language="HUN")
    with pytest.raises(ValueError, match="private"):
        capture(29, command(101, "C:/users/private.pln"))


def test_failed_or_empty_scan_does_not_replace_catalog(tmp_path):
    path = tmp_path / "catalog.json"
    path.write_text("invalid", encoding="utf-8")
    with pytest.raises(ValueError):
        generator.update(path, [capture(28, command(101, "View"))])
    with pytest.raises(ValueError):
        generator.update(path, [])
    assert path.read_text(encoding="utf-8") == "invalid"


def test_scan_skips_localized_instances(monkeypatch, tmp_path):
    def header(language):
        info = ProductInfo(version=30, buildNumber=3000, languageCode=language)
        app = SimpleNamespace(get_app_commands=lambda: [command(101, language)])
        return SimpleNamespace(product_info=info, unified=SimpleNamespace(tapir=SimpleNamespace(application=app)))

    headers = {19723: header("INT"), 19724: header("HUN")}
    path = tmp_path / "catalog.json"
    monkeypatch.setattr(generator, "OUTPUT", path)
    monkeypatch.setattr(generator, "MultiConn", lambda: SimpleNamespace(open_port_headers=headers))
    monkeypatch.setattr(generator, "is_tapir_session_ready", lambda *_: True)
    monkeypatch.setattr("sys.argv", ["generate_menu_catalog.py"])
    generator.main()
    assert json.loads(path.read_bytes())["101"]["title"] == "INT"


def test_partial_refresh_preserves_earlier_titles_and_removes_redundant_overrides(tmp_path):
    path = tmp_path / "catalog.json"
    old = [capture(v, command(26630, "System Settings")) for v in (25, 26)]
    current = capture(27, command(26630, "Railing Settings"))
    generator.update(path, old)
    generator.update(path, [current])
    expected = path.read_bytes()
    assert json.loads(expected)["26630"]["overrides"] == {"25": "System Settings", "26": "System Settings"}
    generator.update(path, [current, *old])
    assert path.read_bytes() == expected
    generator.update(path, [capture(26, command(26630, "Railing Settings"))])
    assert json.loads(path.read_bytes())["26630"]["overrides"] == {"25": "System Settings"}
