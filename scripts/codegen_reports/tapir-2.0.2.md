# Tapir 2.0.2 / multiconn 0.10.2

Updated from Tapir 2.0.1 / multiconn 0.10.1 using the published distribution and exact multiconn release tags. Upstream Tapir commands increase from 830 to 835; Official stays at 73. Generated tools increase from 842 to 847 (799 Tapir, 48 Official), plus the unchanged custom `elements_query` tool, for 848 dispatchable commands.

- Retain all five additions: `DuplicateAttributes`, `GetPolygonVertexIdsOfElements`, `GetZoneStampOfDefaults`, `SetZoneStampOfDefaults`, and `ModifyRadialDimensions`. Each adds information or controls unavailable through retained Official commands or custom discovery.
- Page `GetPolygonVertexIdsOfElements.polygonVertexIdsOfElements` and `GetViewSettings.viewSettings`: nested polygon points and newly returned custom layer states can dominate the response. A single element/view can still be large with fixed outer-list pagination.
- Existing library-picture extraction remains compatible: both preview fields and both string arrays are unchanged; new error strings remain in JSON. No exclusions were added or retired. The unresolved [SetCurrent3DStyle implementation exclusion](../../.agents/skills/tapir-mcp-codegen/references/schema-exclusions.md#setcurrent3dstyle) remains unaffected.

No pending human decisions.
