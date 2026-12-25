"""Validate reviewed command metadata against the exact release schemas."""

import ast
import hashlib
import json
from collections.abc import Iterator
from pathlib import Path

from tapir_archicad_mcp.results.contracts import CommandMetadata, Presentation


def check_duplicate_identities() -> None:
    source = Path(__file__).resolve().parents[1] / "src" / "tapir_archicad_mcp" / "command_metadata.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    mapping = next(
        node.value
        for node in tree.body
        if isinstance(node, ast.AnnAssign)
        and isinstance(node.target, ast.Name)
        and node.target.id == "COMMAND_METADATA"
    )
    keys = [ast.literal_eval(key) for key in mapping.keys]
    if len(set(keys)) != len(keys):
        raise ValueError("Duplicate command identities in COMMAND_METADATA.")


def _references(node) -> Iterator[str]:
    if isinstance(node, dict):
        if "$ref" in node:
            yield node["$ref"]
        for key, child in node.items():
            if key != "$defs":
                yield from _references(child)
    elif isinstance(node, list):
        for child in node:
            yield from _references(child)


def _resolve(document: dict, pointer: str) -> dict:
    node = document
    for key in pointer.removeprefix("#/").split("/"):
        node = node[key.replace("~1", "/").replace("~0", "~")]
    return node


def review_fingerprint(name: str, command: dict, document: dict) -> str:
    """Include the command description, both models and every referenced definition."""
    roots = [document["$defs"].get(name + suffix) for suffix in ("Parameters", "Result")]
    closure = {}
    pending = list(_references(roots))
    while pending:
        pointer = pending.pop()
        if pointer not in closure:
            closure[pointer] = _resolve(document, pointer)
            pending.extend(_references(closure[pointer]))
    reviewed = [command["description"], command["group"], roots, closure]
    serialized = json.dumps(reviewed, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()[:20]


def _variants(node: dict, document: dict) -> Iterator[dict]:
    if "$ref" in node:
        yield from _variants(_resolve(document, node["$ref"]), document)
    elif "anyOf" in node or "oneOf" in node:
        for branch in node.get("anyOf", node.get("oneOf")):
            yield from _variants(branch, document)
    elif node.get("type") != "null":
        yield node


def _fields(model: dict, field: str, document: dict) -> list[dict]:
    return [
        variant["properties"][field] for variant in _variants(model, document) if field in variant.get("properties", {})
    ]


def _list_fields(model: dict, document: dict) -> set[str]:
    return {
        field
        for variant in _variants(model, document)
        for field, schema in variant.get("properties", {}).items()
        if any(option.get("type") == "array" for option in _variants(schema, document))
    }


def _array_items(model: dict, field: str, document: dict) -> list[dict]:
    fields = _fields(model, field, document)
    variants = [variant for field_schema in fields for variant in _variants(field_schema, document)]
    if not variants or any(item.get("type") != "array" for item in variants):
        raise ValueError(f"Expected a list at {field!r}.")
    return [item["items"] for item in variants]


def _items(node: dict, document: dict) -> list[dict]:
    resolved = _resolve(document, node["$ref"]) if "$ref" in node else node
    branches = resolved.get("anyOf", resolved.get("oneOf"))
    if branches is not None:
        return [option for branch in branches for option in _items(branch, document)]
    return [node]


def _name(node: dict) -> str:
    return node.get("$ref", "").rsplit("/", 1)[-1]


def validate_command(name: str, command: dict, document: dict, metadata: CommandMetadata) -> None:
    if not isinstance(metadata, CommandMetadata) or not isinstance(metadata.presentation, Presentation):
        raise ValueError("Expected typed command metadata and presentation.")
    definitions = document["$defs"]
    parameters = definitions.get(name + "Parameters", {})
    output = definitions.get(name + "Result", {})
    if contract := metadata.positional:
        _array_items(parameters, contract.input_field, document)
        output_items = _array_items(output, contract.output_field, document)
        for model in contract.partial_output_types:
            if model not in {_name(branch) for item in output_items for branch in _items(item, document)}:
                raise ValueError(f"Stale partial result model {model!r}.")
    elif not metadata.reason and _list_fields(parameters, document) and _list_fields(output, document):
        raise ValueError("Results follow the input list by default. Declare it as positional, or give the reason.")
    for outcome in metadata.outcome_lists:
        _array_items(output, outcome.field, document)
        if outcome.follows_input and not metadata.positional:
            raise ValueError(f"{outcome.field!r} follows the input, so the command must be positional.")
    if name.startswith("Get") and not metadata.only_reads and not metadata.reason:
        raise ValueError("A Get command is expected to only read. Declare only_reads, or give the reason.")
    if len(metadata.paired_inputs) == 1:
        raise ValueError("Paired inputs are at least two lists.")
    for field in metadata.paired_inputs:
        _array_items(parameters, field, document)
    if metadata.inline_if_true:
        field = metadata.inline_if_true
        candidates = [variant for schema in _fields(output, field, document) for variant in _variants(schema, document)]
        if not candidates or any(item.get("type") != "boolean" for item in candidates):
            raise ValueError(f"Invalid result variant flag {field!r}.")
    expected = review_fingerprint(name, command, document)
    if metadata.reviewed != expected:
        raise ValueError(f"Command description or referenced models need review (fingerprint {expected}).")


def validate_source(source: str, commands: dict, document: dict, metadata: dict) -> None:
    actual = {name for owner, name in metadata if owner == source}
    if actual != commands.keys():
        raise ValueError(
            f"{source} command metadata mismatch. Missing: {sorted(commands.keys() - actual)}. "
            f"Stale: {sorted(actual - commands.keys())}."
        )
    issues = []
    for name, command in commands.items():
        try:
            validate_command(name, command, document, metadata[source, name])
        except ValueError as exc:
            issues.append(f"{source}/{name}: {exc}")
    if issues:
        raise ValueError("\n".join(issues))
