# Tapir 2.2.0 / multiconn 0.11.1

Updated from Tapir 2.0.2 / multiconn 0.10.2 using the published distribution and exact multiconn release tags. Upstream Tapir commands increase from 835 to 840; Official stays at 73. Generated tools increase from 847 to 852 (804 Tapir, 48 Official), plus the unchanged custom `elements_query` tool, for 853 dispatchable commands.

- Retain all five additions: `ExecuteCommands`, `GetElementTable`, `GetModelSummary`, `GetPropertyValueSummary`, and `ModifyCurtainWallClasses`. They add transactional editing with rollback/dry-run, compact tables, model/property aggregates and curtain-wall class defaults unavailable through existing dispatch/discovery or equivalent Official tools.
- Page `GetElementTable.rows` and `GetModelSummary.byClassification`. Exhaust MCP snapshot pages before advancing the table's upstream `nextOffset`; sibling totals/headers repeat. Optional classification paging leaves other summary lists intact. Property summaries use upstream `maxValues`/`samplesPerValue`: paging their at-most-20 outer items would not bound nested values.
- No exclusions added or retired. RGB constraints do not change the duplicate-capability reasons for Tapir `GetPenTables`, `GetZoneCategories` or `CreateGraphicalOverrideRule`. The unresolved [SetCurrent3DStyle implementation exclusion](../../.agents/skills/tapir-mcp-codegen/references/schema-exclusions.md#setcurrent3dstyle) remains unaffected. New commands return no images; existing extraction shapes remain compatible.

No pending human decisions.
