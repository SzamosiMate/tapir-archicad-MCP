"""Lexical search and bounded continuations for the command catalogue."""

import json
import math
import re
from collections import Counter, OrderedDict
from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from itertools import zip_longest
from secrets import token_urlsafe
from threading import Lock
from time import monotonic
from typing import Annotated, Literal

from mcp.server.mcpserver.exceptions import ToolError
from multiconn_archicad.constants import DEFAULT_PORT_RANGE
from pydantic import BaseModel, Field

from tapir_archicad_mcp.search_terms import search_terms, search_words
from tapir_archicad_mcp.tools.custom.menu import menu_entries
from tapir_archicad_mcp.tools.custom.search_entry import RankedCommand, SearchEntry, normalize_title
from tapir_archicad_mcp.tools.tool_registry import TOOL_DISCOVERY_CATALOG

PAGE_BYTES = 28 * 1024
# Matches per response, taken from the phrases in turn. With as many phrases, each can still contribute one.
ROUND_ROBIN_LIMIT = 12
QUERY_TTL_SECONDS = 30 * 60
MAX_QUERY_STATES = 1024
_QUERY_ID_LENGTH = 12
_MULTIWORD_GROUPS = ("custom_data", "design_options", "project_data", "solid_ops")
_IDENTIFIER = re.compile(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)+")


class PhraseMatches(BaseModel):
    keyword_index: int
    commands: list[str]
    remaining: int
    exact_status: Literal["found", "missing", "outside_groups"] | None = None


class SearchPage(BaseModel):
    matches: list[RankedCommand]
    exact_matches: list[PhraseMatches]
    remaining: int
    query_id: str


class BrowsePage(BaseModel):
    names: str
    remaining: int
    query_id: str


class CatalogueResult(BaseModel):
    result: SearchPage | BrowsePage


@dataclass(frozen=True)
class SeenCommands:
    compact: frozenset[str] = frozenset()
    full: frozenset[str] = frozenset()


@dataclass(frozen=True)
class SearchContext:
    port: int | None = None
    seen: SeenCommands = SeenCommands()
    query_id: str | None = None


@dataclass
class SearchCatalog:
    entries: dict[str, SearchEntry]
    outside_groups: set[str]


def archicad_list_commands(
    groups: Annotated[list[str] | None, Field(description="Group IDs to search or browse together.")] = None,
    keywords: Annotated[
        list[Annotated[str, Field(max_length=256)]] | None,
        Field(
            max_length=ROUND_ROBIN_LIMIT,
            description=f"Up to {ROUND_ROBIN_LIMIT} independent phrases or exact command names. "
            "Batch distinct workflow steps.",
        ),
    ] = None,
    query_id: Annotated[
        str, Field(description="Latest query_id from the previous response. Reuse it on every follow-up for this task.")
    ] = "",
    port: Annotated[
        int | None,
        Field(
            ge=DEFAULT_PORT_RANGE.start,
            lt=DEFAULT_PORT_RANGE.stop,
            description="Include this Archicad's menu. Required whenever groups includes menu.",
        ),
    ] = None,
) -> CatalogueResult:
    """Search by keyword phrases or exact command names. Batch separate workflow steps and narrow by groups as needed.

    Supply port when known to include native menu actions alongside API commands. Search built-ins in English.
    Explicit group menu always requires port, even on follow-ups. Otherwise a search chain remembers its port.
    Use each returned name directly for schema lookup and execution on the same port. Menu names such as
    menu_1311 appear before the first | when browsing. Add-ons and unknown actions use their live labels.

    For every follow-up on the same user request, pass the latest query_id from the previous response, even when
    replacing all keywords or changing groups. Omit query_id to start a new task or restart an unavailable chain.

    The matches list returns up to 12 pooled ranked command names with descriptions. An exact name in scope
    returns that name and its status in exact_matches by keyword_index. Omit keywords to browse names."""
    phrases = [(index, keyword.strip()) for index, keyword in enumerate(keywords or []) if keyword.strip()]
    group_ids = {group.strip().casefold() for group in groups or [] if group.strip()}
    if "menu" in group_ids and port is None:
        raise ToolError("The menu group requires an explicit port. Use discovery_list_active_archicads.")
    context = _continuations.resolve(query_id, port)
    catalog = _get_catalog(context.port, group_ids)
    page = _search_page(phrases, catalog, context) if phrases else _browse_page(catalog, context)
    return CatalogueResult(result=page)


def command_groups() -> list[str]:
    return sorted({"menu"} | {_command_group(name) for name in TOOL_DISCOVERY_CATALOG})


def _command_group(name: str) -> str:
    return next((group for group in _MULTIWORD_GROUPS if name.startswith(f"{group}_")), name.split("_", 1)[0])


@cache
def _command_entry(name: str, title: str, description: str) -> SearchEntry:
    return SearchEntry(identifier=name, group=_command_group(name), title=title, description=description)


def _get_catalog(port: int | None, groups: set[str]) -> SearchCatalog:
    if groups:
        unknown = groups.difference(command_groups())
        if unknown:
            unknown_groups = ", ".join(sorted(unknown))
            raise ToolError(f"Unknown catalogue groups: {unknown_groups}. See the tool description for group IDs.")

    entries = {}
    outside_groups = set()
    for name, tool in TOOL_DISCOVERY_CATALOG.items():
        entry = _command_entry(name, tool.get("title", name), tool["description"])
        if groups and entry.group not in groups:
            outside_groups.add(name)
        else:
            entries[name] = entry
    if port is not None and (not groups or "menu" in groups):
        entries.update(menu_entries(port))
    return SearchCatalog(entries, outside_groups)


def _search_page(phrases: list[tuple[int, str]], catalog: SearchCatalog, context: SearchContext) -> SearchPage:
    seen = context.seen
    seen_names = seen.compact | seen.full
    exact_matches: list[PhraseMatches] = []
    exact_keys: set[str] = set()
    rankings: list[list[str]] = []
    for index, phrase in phrases:
        identifier = phrase.casefold()
        if identifier in catalog.entries:
            key = catalog.entries[identifier].seen_key
            names = [] if key in seen_names else [identifier]
            exact_keys.add(key)
            exact_matches.append(PhraseMatches(keyword_index=index, commands=names, remaining=0, exact_status="found"))
            continue

        if _IDENTIFIER.fullmatch(identifier):
            status = "outside_groups" if identifier in catalog.outside_groups else "missing"
            exact_matches.append(PhraseMatches(keyword_index=index, commands=[], remaining=0, exact_status=status))
        rankings.append(_rank_keywords(phrase, catalog))

    pooled = dict.fromkeys(name for row in zip_longest(*rankings) for name in row if name is not None)
    candidates = (catalog.entries[identifier] for identifier in pooled)
    available = [entry for entry in candidates if entry.seen_key not in seen.full]
    selected = available[:ROUND_ROBIN_LIMIT]
    matches = [entry.match() for entry in selected]
    full = seen.full.union(entry.seen_key for entry in selected)
    updated = SeenCommands(seen.compact.union(exact_keys).difference(full), full)
    return SearchPage(
        matches=matches,
        exact_matches=exact_matches,
        remaining=len(available) - len(selected),
        query_id=_continuations.save(context, updated),
    )


@dataclass(frozen=True)
class KeywordMatch:
    entry: SearchEntry
    title_hits: frozenset[str]
    literal_hits: frozenset[str]
    synonym_hits: frozenset[str]

    def sort_key(self, query: str, weights: dict[str, float]) -> tuple[bool, float, int, str, str]:
        # A literal title hit counts three times, a synonym twice, a description hit once.
        score = math.fsum(weights[word] for word in self.literal_hits)
        score += 2 * math.fsum(weights[word] for word in self.title_hits | self.synonym_hits)
        extra = len(self.entry.title_terms) - len(self.title_hits) - len(self.synonym_hits)
        exact = self.entry.normalized_title == query
        return not exact, -score, extra, self.entry.title, self.entry.description


def _rank_keywords(query: str, catalog: SearchCatalog) -> list[str]:
    normalized = normalize_title(query)
    terms = search_terms(normalized)
    synonyms = _synonym_terms(normalized) - terms
    frequency: Counter[str] = Counter()
    matches = []
    for entry in catalog.entries.values():
        title_hits = entry.title_terms & terms
        literal_hits = title_hits | (entry.description_terms & terms)
        synonym_hits = entry.title_terms & synonyms
        if literal_hits or synonym_hits:
            frequency.update(literal_hits | synonym_hits)
            matches.append(KeywordMatch(entry, title_hits, literal_hits, synonym_hits))

    weights = {word: math.log1p(len(catalog.entries) / count) for word, count in frequency.items()}
    matches.sort(key=lambda hit: hit.sort_key(normalized, weights))
    return [hit.entry.identifier for hit in matches]


def _synonym_terms(query: str) -> set[str]:
    aliases = _synonyms()
    targets = set()
    for word in search_words(query):
        target = aliases.get(word) or aliases.get(word.removesuffix("s"))
        if target is None and word.endswith(("ches", "shes", "sses", "xes", "zes")):
            target = aliases.get(word[:-2])
        if target is not None:
            targets.add(target)
    return targets


@cache
def _synonyms() -> dict[str, str]:
    path = files("tapir_archicad_mcp.tools.generated").joinpath("discovery_synonyms.json")
    return json.loads(path.read_text(encoding="utf-8"))["aliases"]


def _browse_page(catalog: SearchCatalog, context: SearchContext) -> BrowsePage:
    seen = context.seen
    excluded = seen.compact | seen.full
    available = [entry for entry in catalog.entries.values() if entry.seen_key not in excluded]
    page = BrowsePage(names="", remaining=len(available), query_id="0" * _QUERY_ID_LENGTH)
    # Leave room for the structured result envelope and JSON separators.
    budget = PAGE_BYTES - len(page.model_dump_json().encode()) - 32
    selected: list[str] = []
    lines = []
    for entry in available:
        line = entry.browse_label
        size = len(json.dumps(line, ensure_ascii=False).encode())
        if size > budget:
            break
        budget -= size
        selected.append(entry.seen_key)
        lines.append(line)
    if available and not selected:
        raise ToolError("A command name exceeds the catalogue page size.")
    page.names = "\n".join(lines)
    updated = SeenCommands(seen.compact.union(selected), seen.full)
    page.remaining -= len(selected)
    page.query_id = _continuations.save(context, updated)
    return page


class QueryContinuations:
    """Bound the number and lifetime of immutable search snapshots."""

    def __init__(self) -> None:
        self._snapshots: OrderedDict[str, tuple[float, SearchContext]] = OrderedDict()
        self._lock = Lock()

    def resolve(self, query_id: str, port: int | None) -> SearchContext:
        if not query_id:
            return SearchContext(port)
        with self._lock:
            snapshot = self._snapshots.pop(query_id, None)
            now = monotonic()
            if snapshot is None or snapshot[0] <= now:
                raise ToolError("Invalid or expired query_id. Omit query_id to start a fresh search.")
            self._snapshots[query_id] = (now + QUERY_TTL_SECONDS, snapshot[1])
            previous = snapshot[1]
        if port is None or port == previous.port:
            return previous
        return SearchContext(port, previous.seen)

    def save(self, context: SearchContext, seen: SeenCommands) -> str:
        if context.query_id and seen == context.seen:
            return context.query_id
        with self._lock:
            query_id = token_urlsafe(9)
            while query_id in self._snapshots:
                query_id = token_urlsafe(9)
            if len(self._snapshots) >= MAX_QUERY_STATES:
                self._snapshots.popitem(last=False)
            self._snapshots[query_id] = (monotonic() + QUERY_TTL_SECONDS, SearchContext(context.port, seen, query_id))
            return query_id


_continuations = QueryContinuations()
