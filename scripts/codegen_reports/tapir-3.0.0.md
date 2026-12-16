# Tapir 3.0.0

Tapir 2.2.0 → 3.0.0 and multiconn 0.11.1 → 0.11.2. Tapir commands increased from 840 to 843. Generated wrappers stayed at 804 Tapir and 48 Official (73 upstream). The offline catalog stays at 853 commands including elements_query.

- Reserve `GetAppCommands` and `ExecuteAppCommand` for separate menu discovery and dispatch support. Exposing raw wrappers would make agents handle the full menu catalog and native IDs. Keep `ShowScriptProgress` with the other excluded Tapir Palette UI commands.
- Page five expanded or high-volume reads covering loads, cameras, classifications, library parameters and section details. A page can still contain large nested items.
- [SetCurrent3DStyle](../../.agents/skills/tapir-mcp-codegen/references/schema-exclusions.md#setcurrent3dstyle) remains excluded. No pending decisions.
