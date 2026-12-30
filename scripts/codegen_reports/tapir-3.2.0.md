# Tapir 3.2.0

Tapir 3.1.0 → 3.2.0 and multiconn 0.11.4 → 0.12.0. Upstream commands grew from 845 to 852 Tapir and 73 to 77 Official. Generated tools grew from 854 to 861 (812 Tapir and 49 Official).

Expose six Tapir commands. Keep only GetOperationProfileAttributes from the Archicad 30 additions for its unique occupancy and load data. Skip GetElementOwner because Tapir GetReservationStatusOfElements already identifies the owner and reports reservation state. Skip ShowQuickPick as an interactive script dialog. Tapir already reports attribute creation details and supports multi-domain MEP systems. Keep Tapir folder creation for earlier Archicad versions. UpdateDrawings now reports outcomes per drawing. Element queries require Tapir 2.0.1 or later.

[SetCurrent3DStyle](../../.agents/skills/tapir-mcp-codegen/references/schema-exclusions.md#setcurrent3dstyle) still refuses to switch styles. No pending decisions.
