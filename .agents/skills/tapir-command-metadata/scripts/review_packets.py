"""Print compact review packets for command metadata, and restamp reviewed fingerprints.

Run from the repository root after the codegen preflight has cached both releases:

    uv run --locked python .agents/skills/tapir-command-metadata/scripts/review_packets.py \
        --cache-dir .tmp/codegen-preflight --previous 0.10.0 --target 0.11.2 [--only added|changed] [NAME ...]

A packet shows the description (with the previous one when it changed), the top-level parameter and result
fields, what the schema says about the lists among them, list item variants with error models marked, candidate
outcome lists the entry does not declare, and the current entry. "scope: deep" means the top-level shapes are unchanged and only nested models moved.

Only commands whose fingerprint changed are printed. `--all` prints every command for a full pass, and
`--source official` the commands of the official API.

After reviewing, update entries by hand where a decision changes, then restamp the reviewed commands:

    ... review_packets.py --cache-dir ... --target 0.11.2 --stamp NAME [NAME ...]
"""

import argparse
import difflib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]

from generator_config import OFFICIAL_CONFIG, TAPIR_CONFIG
from metadata_check import _variants, review_fingerprint

from tapir_archicad_mcp.command_metadata import COMMAND_METADATA

ORGANIZED = "code_generation/unified/temp_files/01_organized_commands.json"
SOURCES = {
    "tapir": (TAPIR_CONFIG, "code_generation/tapir/schema/tapir_master_schema.json"),
    "official": (OFFICIAL_CONFIG, "code_generation/official/schema/official_api_master_schema.json"),
}
METADATA_FILE = ROOT / "src" / "tapir_archicad_mcp" / "command_metadata.py"


def load(cache: Path, version: str, source: str = "tapir") -> tuple[dict, dict]:
    config, schema = SOURCES[source]
    base = cache / version
    organized = json.loads((base / ORGANIZED).read_text(encoding="utf-8"))
    document = json.loads((base / schema).read_text(encoding="utf-8"))
    commands = {}
    for group, items in organized.get(source, {}).items():
        for command in items:
            name = command["name"].removeprefix(config.prefix_to_strip)
            if name not in config.commands_to_exclude:
                commands[name] = {**command, "group": group}
    return commands, document


def resolve(node: dict, document: dict) -> dict:
    seen = set()
    while "$ref" in node and node["$ref"] not in seen:
        seen.add(node["$ref"])
        node = document["$defs"][node["$ref"].rsplit("/", 1)[-1]]
    return node


def is_error(name: str, document: dict) -> bool:
    model = document["$defs"].get(name, {})
    return "error" in model.get("properties", {})


def shape(node: dict, document: dict, depth: int = 0) -> str:
    """A one-line structural summary: model names, lists, unions and primitives."""
    if "$ref" in node:
        name = node["$ref"].rsplit("/", 1)[-1]
        return name + ("!" if is_error(name, document) else "")
    for key in ("anyOf", "oneOf"):
        if key in node:
            options = [shape(option, document, depth) for option in node[key] if option.get("type") != "null"]
            return "|".join(options) if len(options) > 1 else (options[0] if options else "null")
    if node.get("type") == "array":
        return "[" + shape(node.get("items", {}), document, depth + 1) + "]"
    if node.get("enum"):
        return "enum"
    if node.get("type") == "object" and "properties" in node and depth < 1:
        return "{" + ",".join(node["properties"]) + "}"
    return node.get("type", "any")


def fields(model_name: str, document: dict) -> list[str]:
    model = document["$defs"].get(model_name)
    if model is None:
        return []
    model = resolve(model, document)
    variants = model.get("anyOf") or model.get("oneOf") or [model]
    lines = []
    for index, variant in enumerate(variants):
        variant = resolve(variant, document)
        prefix = f"v{index}." if len(variants) > 1 else ""
        required = set(variant.get("required", []))
        for field, schema in variant.get("properties", {}).items():
            mark = "" if field in required else "?"
            lines.append(f"{prefix}{field}{mark}: {shape(schema, document)}")
    return lines


def list_notes(model_name: str, document: dict) -> list[str]:
    """What the schema says about each top-level list. Order and pairing are often promised only here."""
    notes = {}
    for variant in _variants(document["$defs"].get(model_name, {}), document):
        for field, schema in variant.get("properties", {}).items():
            if schema.get("description") and any(
                option.get("type") == "array" for option in _variants(schema, document)
            ):
                notes[field] = f"  {field}: {schema['description']}"
    return list(notes.values())


def candidates(model_name: str, document: dict) -> set[str]:
    """Top-level result lists whose items include an error model."""
    found = set()
    for line in fields(model_name, document):
        field, _, kind = line.partition(": ")
        if kind.startswith("[") and "!" in kind:
            found.add(field.split(".")[-1].rstrip("?"))
    return found


def declared(metadata) -> set[str]:
    names = {outcome.field for outcome in metadata.outcome_lists}
    if metadata.positional:
        names.add(metadata.positional.output_field)
    return names


def packet(
    name: str, new: dict, document: dict, old: dict | None, old_document: dict | None, source: str = "tapir"
) -> str:
    command = new[name]
    lines = [f"## {name}  ({command['group']})"]
    metadata = COMMAND_METADATA.get((source, name))
    status = "added" if old is None or name not in old else "changed"
    if status == "changed":
        before = (fields(name + "Parameters", old_document), fields(name + "Result", old_document))
        after = (fields(name + "Parameters", document), fields(name + "Result", document))
        lines.append("scope: " + ("top-level" if before != after else "deep"))
        if old[name]["description"] != command["description"]:
            diff = difflib.ndiff(old[name]["description"].split(), command["description"].split())
            changes = " ".join(word for word in diff if word[:1] in "+-")
            lines.append(f"description change: {changes}")
        if before != after:
            for label, a, b in (("params", before[0], after[0]), ("result", before[1], after[1])):
                for line in difflib.unified_diff(a, b, lineterm="", n=0):
                    if line[:1] in "+-" and not line.startswith(("+++", "---")):
                        lines.append(f"  {label} {line}")
    lines.append("description: " + command["description"])
    lines.append("params: " + "; ".join(fields(name + "Parameters", document)))
    lines += list_notes(name + "Parameters", document)
    lines.append("result: " + "; ".join(fields(name + "Result", document)))
    lines += list_notes(name + "Result", document)
    outcome_lists = candidates(name + "Result", document)
    if metadata is not None and outcome_lists - declared(metadata):
        lines.append(f"UNDECLARED error lists: {sorted(outcome_lists - declared(metadata))}")
    lines.append(f"entry: {metadata!r}" if metadata else "entry: none")
    return "\n".join(lines)


def stamp(names: list[str], new: dict, document: dict, source: str) -> None:
    text = METADATA_FILE.read_text(encoding="utf-8")
    for name in names:
        fingerprint = review_fingerprint(name, new[name], document)
        pattern = re.compile(
            r'(\("' + source + r'", "' + re.escape(name) + r'"\): CommandMetadata\(.*?reviewed=")[0-9a-f]+(")',
            re.DOTALL,
        )
        text, count = pattern.subn(lambda m, stamp=fingerprint: m.group(1) + stamp + m.group(2), text, count=1)
        if count != 1:
            raise SystemExit(f"No reviewed entry to stamp for {name}.")
    METADATA_FILE.write_text(text, encoding="utf-8", newline="\n")
    print(f"Stamped {len(names)} entries.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--previous")
    parser.add_argument("--source", choices=SOURCES, default="tapir")
    parser.add_argument("--all", action="store_true", help="Print every command, not only those needing a review")
    parser.add_argument("--only", choices=["added", "changed"])
    parser.add_argument("--stamp", action="store_true", help="Restamp the named, reviewed entries")
    parser.add_argument("names", nargs="*")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    new, document = load(args.cache_dir, args.target, args.source)
    if args.stamp:
        stamp(args.names, new, document, args.source)
        return
    old, old_document = load(args.cache_dir, args.previous, args.source) if args.previous else (None, None)
    names = args.names or sorted(new)
    for name in names:
        metadata = COMMAND_METADATA.get((args.source, name))
        if metadata is None:
            status = "added"
        elif metadata.reviewed != review_fingerprint(name, new[name], document):
            status = "changed"
        elif args.all:
            status = "unchanged"
        else:
            continue
        if args.only in (None, status):
            print(packet(name, new, document, old, old_document, args.source), end="\n\n")


if __name__ == "__main__":
    main()
