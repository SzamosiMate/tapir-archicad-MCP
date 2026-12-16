"""Merge built-in labels from running Archicad INT instances into the bundled catalog."""

import argparse
import json
import re
from collections.abc import Iterable
from pathlib import Path
from tempfile import NamedTemporaryFile

from multiconn_archicad import MultiConn, ProductInfo, is_tapir_session_ready
from multiconn_archicad.models.tapir.types import AppCommand
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

OUTPUT = Path(__file__).resolve().parents[1] / "src/tapir_archicad_mcp/tools/custom/menu_catalog.json"

# Never publish account names, the last edit, the active tool or transient UI state.
STABLE_TITLES = {
    769: "Undo",
    770: "Redo",
    771: "Repeat Last Command",
    776: "Select All (Active Tool)",
    797: "Tool Settings",
    1025: "Undo",
    1026: "Redo",
    1027: "Repeat Last Command",
    2571: "Toggle Full Screen",
    2582: "Close Tab",
    2837: "Show/Hide Tab Bar",
    2843: "Show/Hide Scroll Bar",
    2844: "Show/Hide Quick Options Bar",
    3329: "Show/Hide Tooltips",
    3348: "Graphisoft ID",
    3349: "Sign In/Out",
    3352: "Show/Hide Learning Content",
}


class Label(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    title: str
    category: str
    version: int
    build: int
    overrides: dict[int, str] = Field(default_factory=dict)


Catalog = dict[int, Label]


def capture(info: ProductInfo, commands: Iterable[AppCommand]) -> Catalog:
    if info.languageCode != "INT":
        raise ValueError(f"Expected INT, got {info.languageCode}")
    labels = {}
    for command in commands:
        key = command.appCommandId
        if key.developerId or key.productId:
            continue
        number = key.commandId
        title = STABLE_TITLES.get(number, command.text.strip()).removesuffix("...").removesuffix("…").strip()
        category = command.category.strip()
        if not title or re.search(r"[@\\\r\n]|://|[A-Za-z]:/|\.(?:pla|pln)\b", title + category, re.IGNORECASE):
            raise ValueError(f"Review potentially private or empty label for command {number} before exporting.")
        labels[number] = Label(title=title, category=category, version=info.version, build=info.buildNumber)
    if not labels:
        raise ValueError("No built-in commands returned by Archicad.")
    return labels


def merge(existing: Catalog, captures: Iterable[Catalog]) -> Catalog:
    """Keep the newest definition per ID and the distinct titles of earlier versions."""
    by_version: dict[int, Catalog] = {}
    for catalog in captures:
        for number, label in catalog.items():
            version = by_version.setdefault(label.version, {})
            if number not in version or version[number].build <= label.build:
                version[number] = label

    merged = existing.copy()
    for version in sorted(by_version, reverse=True):
        for number, label in by_version[version].items():
            previous = merged.get(number)
            if previous is None:
                merged[number] = label
                continue
            if version == previous.version and label.build < previous.build:
                continue
            overrides = previous.overrides.copy()
            if version < previous.version:
                overrides[version] = label.title
                label = previous
            elif label.title != previous.title:
                # Preserve the old default for supported versions absent from a partial scan.
                for older in range(25, min(previous.version + 1, version)):
                    if older not in by_version:
                        overrides.setdefault(older, previous.title)
            overrides = {v: t for v, t in sorted(overrides.items()) if t != label.title}
            merged[number] = label.model_copy(update={"overrides": overrides})
    return merged


def update(path: Path, captures: list[Catalog], *, dry_run: bool = False) -> None:
    if not captures:
        raise ValueError("Open an Archicad INT project with Tapir 3.0.0 or later.")
    existing = TypeAdapter(Catalog).validate_json(path.read_bytes()) if path.exists() else {}
    merged = merge(existing, captures)
    observed = set().union(*captures)
    added = sorted(merged.keys() - existing.keys())
    retained = sorted(existing.keys() - observed)
    print(f"{len(merged)} built-ins, {len(added)} added, {len(retained)} absent from this scan and retained.")
    if existing and added:
        print("Added IDs:", added)
    if retained:
        print("Retained IDs:", retained)
    for number in sorted(existing):
        old, new = existing[number], merged[number]
        if (old.title, old.category) != (new.title, new.category):
            print(f"{number}: {old.category} / {old.title} -> {new.category} / {new.title}")
        if old.overrides != new.overrides:
            print(f"{number} overrides: {old.overrides} -> {new.overrides}")
    if dry_run or merged == existing:
        return
    # Keep one entry per line for reviewable diffs. Publish only a complete scan.
    lines = [
        f'  "{number}": {json.dumps(merged[number].model_dump(exclude_defaults=True), ensure_ascii=False)}'
        for number in sorted(merged)
    ]
    with NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", newline="\n", delete=False) as file:
        file.write("{\n" + ",\n".join(lines) + "\n}\n")
    Path(file.name).replace(path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Report changes without writing the catalog.")
    args = parser.parse_args()
    captures = []
    headers = MultiConn().open_port_headers
    for port, header in sorted(headers.items()):
        info = header.product_info
        if (
            not isinstance(info, ProductInfo)
            or info.languageCode != "INT"
            or not is_tapir_session_ready(header, "3.0.0")
        ):
            print(f"Skipping port {port}. Requires Archicad INT with Tapir 3.0.0 or later.")
            continue
        commands = header.unified.tapir.application.get_app_commands()
        labels = capture(info, commands)
        print(f"AC{info.version} INT build {info.buildNumber}, port {port}: {len(labels)} built-ins")
        captures.append(labels)
    try:
        update(OUTPUT, captures, dry_run=args.dry_run)
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
