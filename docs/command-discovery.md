# Command discovery

`archicad_list_commands` uses lexical search over command names and descriptions. Batch phrases for separate workflow steps in `keywords`, and use `groups` to narrow the search. This search finds commands for locating and publishing a Publisher Set.

```json
{"groups":["navigator"],"keywords":["find configured publisher sets","publish a publisher set"]}
```

- Group IDs are listed in the tool description. Omit `keywords` to browse command names.
- Ranked search takes one hit from each phrase in turn and returns up to 12 unique commands with descriptions in `matches`.
- Exact command names report their status in `exact_matches`, with `keyword_index` pointing to the input phrase. An exact hit returns the name. If the name already appeared in the chain, the reply confirms the status. A ranked search can still return the description for a command seen by name alone.
- Pass the latest `query_id` on every follow-up for the same user request, including when you replace the keywords or change groups. The page's `remaining` counts ranked candidates whose descriptions are still available for the current search.
- The 12-character ID refers to an in-memory search snapshot. It can expire after 30 minutes of inactivity, be evicted under load, or become unavailable after a restart. Omit it to start a fresh search.
- Use `archicad_get_command_schema` to verify arguments and behavior before running a selected command.

Keyword searches rank API and menu titles the same way. An exact title wins. For example, `CreateLabels` matches “create labels”. The ranker weights title and group terms more heavily than description terms. Menu categories supply the description terms. Ties favor fewer unmatched terms, then title and description. Numeric menu identifiers participate only in exact command lookup.

The tool generator refreshes the alias lookup from the current command names and a pinned [Open English WordNet](https://en-word.net/downloads) snapshot, cached locally after its first download. The server reads the bundled file during search.

## Native menu actions

Start a search without a port for the offline catalog. Supply an active Archicad port to include that instance's menu actions. Search known built-ins by English title or category on every installation. Add-ons and unknown IDs keep their live labels. For example, a combined search can use

```json
{"port":19723,"keywords":["label every selected element"]}
```

To restrict results to menus, set `groups` to `["menu"]`. An explicit `menu` group always requires an explicit `port`, including mixed groups and follow-ups. Other follow-ups remember the last port in the chain. Start a fresh chain without a port to return to offline discovery. Groups that exclude menus skip menu loading.

The first menu search reads the command table for that connection. Reconnecting builds a fresh index on the next search. Tapir flags likely dialogs by their trailing ellipsis. Discovery omits flagged items and retains disabled actions because a change in selection can enable them. Cached labels can become stale. Built-in Undo and Redo use stable search labels.

Each menu result has its own executable name. Browse lines start with the identifier, followed by category and label. Use the exact name from discovery for both `archicad_get_command_schema` and `archicad_call_tool`. Choose between identical titles by category. Built-in IDs use `menu_<command>`. Add-ons use `menu_<command>_<developer>_<product>`.

For example, after checking the schema of `menu_1311` (Label Selected Elements), call `archicad_call_tool` with

```json
{"name":"menu_1311","arguments":{"port":19723}}
```

For Guide Lines the corresponding call is

```json
{"name":"menu_7937","arguments":{"port":19723,"params":{"desiredChecked":true}}}
```

The schema describes the argument shape offline. Execution checks membership in the target connection's filtered menu catalog. Use the same port for search and execution.

Only marked switches accept and require `desiredChecked`. The executor reads the current checkmark and returns `changed: false` when the requested state already holds. Otherwise it posts the action. Reading and posting are separate operations. Tapir can reject a disabled action, and a successful post does not confirm the final state. The optional `text` guard must match the live label exactly. Omit it unless you know the exact label in the target installation's language.

Tapir supplies a checkmark for both binary switches and mutually exclusive choices. It cannot distinguish an unchecked switch from a plain action. The executor recognizes a curated set of built-in IDs. For other items confirm what the action does before using it as a toggle.

### Updating the English menu catalog

Open a project in one or more Archicad INT versions with Tapir 3.0.0 or later. Run these commands from the repository root to preview and then apply the update.

```sh
uv run --locked python scripts/generate_menu_catalog.py --dry-run
uv run --locked python scripts/generate_menu_catalog.py
```

You can scan versions separately in any order. The script keeps missing IDs and uses the newest observed Archicad version and build for each built-in. When names differ, the optional `overrides` map records the English title for each older major version. A scan of the same build can refresh its labels. Review changes in `src/tapir_archicad_mcp/tools/custom/menu_catalog.json` for context-dependent or private text before committing. Restart the MCP server to load the updated file. Only commands reported by the connected instance can appear in its menu results.

## Final result-policy benchmark

Two result formats were tested on 50 new non-obvious prompts with one GPT-6 Luna High run per prompt and format. The suite covered 20 terminology cases, 20 multi-command workflows, and 10 requests for unavailable capabilities. Both formats used the same 801-command catalogue, lexical ranker, WordNet aliases, exact-name handling, and continuation logic. The comparison includes each format's page limit. Two answer-key corrections were applied to both formats.

| Measure | Three per phrase | Round robin, 12 pooled |
| --- | ---: | ---: |
| Correct after audit | 47/50 | **49/50** |
| Multi-command workflows correct | 20/20 | 20/20 |
| Mean observed-use credits per shared success | 0.0451 | **0.0382** |
| Mean credits at the same cache split | 0.0444 | **0.0389** |
| Mean discovery calls per shared success | 1.79 | **1.45** |
| Median elapsed time per shared success | 15.28 s | **14.76 s** |
| Follow-up searches using a continuation ID | 39/40 | 28/28 |

Production uses round robin. The two additional correct answers came from terminology cases, and that margin leaves the accuracy difference uncertain. Across the 47 prompts both formats got right, round robin returned larger catalogue responses and used fewer discovery calls. Estimated credits fell by **12%** when pricing both formats at the same cache shares of 87.9% on initial input and 90.2% on follow-up input. Removing the pair where the per-phrase agent printed the full Codex tool registry reduced the credit saving to **8%**. [Codex Luna credit rates](https://learn.chatgpt.com/docs/pricing#token-rates)

Mean elapsed time was 17.67 s for round robin and 16.59 s for per-phrase search. The round-robin mean includes a 132-second outlier.

## Earlier catalogue benchmark

Lexical + chain and Hybrid + chain each answered **19 of 20** prompts correctly after auditing the benchmark. Hybrid had a **3–4%** estimated credit advantage across the three scenarios. Lexical avoids the embedding model and vector index, and used about **74% fewer estimated credits** than the full catalogue in fresh sessions. The test ran each prompt once per variant across two rounds with slightly different agent instructions.

The bars show mean estimated credits per successful run. The search portion includes every schema probe and retry. The penalty models one additional model request per redundant command listed in the final workflow. The moderate and heavy projections add 32,000 and 128,000 warm cached tokens, respectively, to every model request. The benchmark used a longer continuation token and one combined result list.

### Empty context

![Mean credits per successful run with empty context across seven command discovery variants](images/command-discovery-empty.svg)

### Moderate prior context

![Mean credits per successful run with 32,000 cached prior tokens across seven command discovery variants](images/command-discovery-moderate.svg)

### Heavy prior context

![Mean credits per successful run with 128,000 cached prior tokens across seven command discovery variants](images/command-discovery-heavy.svg)

The full report, runner, prompts, and per-trial measurements are preserved in commit `84503cd`. Read the report with `git show 84503cd:tests/benchmarks/command_discovery/RESULTS.md`.
