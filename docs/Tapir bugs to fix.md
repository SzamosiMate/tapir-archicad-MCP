# Tapir bugs to fix

A log of what testing this MCP server uncovered, to be handed to a separate session. All of it belongs in the Tapir add-on, not here.

- **Tested with:** Tapir 3.1.1 in Archicad 29, on 24 December 2026.
- **Source lines:** Tapir `main` at `e5bc999c4`, in `archicad-addon/Sources`.
- **Local copy:** `C:\Users\szami\source\repos\tapir-archicad-automation`, or a fresh branch from `origin/main`.

## Overview

| # | Command | Problem | Confirmed |
|---|---|---|---|
| 1 | `GetDetailsOfElements` | `elementId` is nested one level too deep | Live and in the source |
| 2 | `SetDetailsOfElements` | Ignores a wall's `bottomOffset`, but reports success | Live and in the source |
| 3 | `SetDetailsOfElements` | Results can come back in a different order than the input | In the source only |
| 4 | `ChangeSelectionOfElements` | Reports success for elements hidden in 3D that are not selected | Live |
| 5 | `GetGDLParametersOfElements` | Returns errors that its schema does not allow | Live and in the source |
| 6 | `CreatePropertyDefinitions` | Does not say that the name already exists | Live and in the source |
| 7 | `SetPropertyValuesOfElements` | Drops the second value for the same property without an error | Live and in the source |
| 8 | `GetDetailsOfElements` | The filter also returns zone stamps as objects | Live |

## 1. `GetDetailsOfElements`: `elementId` is nested twice

**Send:** `{"filter": {"types": ["Zone"]}, "fields": ["elementId", "type"]}`

**Returns:** `{"elementId": {"elementId": {"guid": "…"}}, "type": "Zone"}`

**Schema says:** `{"elementId": {"guid": "…"}, "type": "Zone"}`

**Cause:** `ElementCommands.cpp:5212` and `:5255` add `CreateElementIdObjectState (guid)` under the key `elementId`. That function already wraps the GUID in its own `elementId`.

**Fix:** use `CreateGuidObjectState (guid)` in both places. Scripts that worked around the extra level will need to change, so mention it in the release notes.

**Why it matters:** six of eight test agents needed extra steps to reshape these IDs before they could use them.

## 2. `SetDetailsOfElements`: a wall's `bottomOffset` is ignored

**Send:** `{"elementsWithDetails": [{"elementId": …, "details": {"typeSpecificDetails": {"bottomOffset": 0.5}}}]}`

**Returns:** `success: true`, but the wall still has its old `bottomOffset`.

**Cause:** `WallSettings` in the schema has `bottomOffset`, but the wall branch of `SetDetailsOfElementsCommand::Execute` (from `ElementCommands.cpp:7351`) never reads it.

**Fix:** read it and set the mask, as `height` and `offset` do.

**Same place:** `begThickness` and `endThickness` are also skipped without a message when the wall is not a trapezoid. The schema says they are for trapezoid walls, so an error would be enough.

## 3. `SetDetailsOfElements`: results in a different order

Doors, windows and skylights whose `drawIndex` needs the host element are handled first. `executionResults` then follows that order (`sortedElements`), not the input. The caller cannot tell, so an error can seem to belong to the wrong element.

**Fix:** keep handling them first, but store each result at its input position and write the list at the end.

**Test:** send a wall first, then a window with `drawIndex: 0` and an invalid value in one of the two.

**Afterwards, in this repo:** `SetDetailsOfElements` can become a normal command that answers in input order in `command_metadata.py`.

## 4. `ChangeSelectionOfElements`: success for hidden elements

**Steps:**

1. In the 3D window, select one column and run Show Selection in 3D (`menu_1807`).
2. Deselect it.
3. Add the 14 walls, which are now hidden, to the selection.

**Returns:** 14 of 14 succeeded. `GetSelectedElements` then returns nothing.

**What is known:** the command already reads the selection back to catch this (`ElementCommands.cpp:8805`), and the installed add-on contains that code. So the check right after selecting seems to still see the elements, although they are gone by the next call. I have not confirmed this in a debugger.

**Possible fix:** check whether the element is visible in 3D before reporting success, instead of relying on the read-back alone.

## 5. Item errors missing from the schema

`GetGDLParametersOfElements` is the example; the same is true for the commands listed below.

Walls and slabs have no GDL parameters, so their items are `{"error": {"code": …, "message": …}}`. The schema only allows `{"parameters": […]}` (`ElementGDLParameterCommands.cpp:663`, `GDLParameterList`).

**Also affected** (3.1.0 source):

| Command | Where the undeclared error is returned |
|---|---|
| `GetConnectedElements` (seen live) | `ElementCommands.cpp:10072`, `10082` |
| `GetSubelementsOfHierarchicalElements` (seen live) | `ElementCommands.cpp:9341`, `9359`, `9380` |
| `GetLayoutSettings` (seen live) | `DocumentCreationCommands.cpp:2347`, `2354`, `2361` |
| `CreatePropertyGroups` (seen live) | `PropertyCommands.cpp:3187`, `3193`, `3200` |
| `GetBuildingMaterialPhysicalProperties` | `AttributeCommands.cpp:1214` |
| `GetDatabaseIdFromNavigatorItemId` | `NavigatorCommands.cpp:567`, `575`, `582` |

**Fix:** allow either the normal item or an error item, as other list commands do.

Our server no longer depends on this. Before, one invalid element made the whole call fail.

## 6. `CreatePropertyDefinitions`: unclear error for an existing name

Creating a property whose name already exists in the group returns only `failed to create the property`. One test agent tried twice and then gave up.

**Fix:** in `ExplainRefusedPropertyDefinition` (`PropertyCommands.cpp`, near line 3480), look for the same name in the group and say so, ideally with the GUID of the existing property.

## 7. `SetPropertyValuesOfElements`: a repeated target is dropped silently

**Send:** two entries in `elementPropertyValues` for the same element and property, with the values `first` and `second`.

**Returns:** `[{"success": true}, {}]`. The property holds `first`.

**Cause** (3.1.0 source): `PropertyCommands.cpp:1656` adds the pair to `resultIndices` without checking whether it is already there, so the result of the second entry is never filled in.

**Fix:** answer the repeated entry with an error, as `SetPropertyValuesOfAttributes` already does (`PropertyCommands.cpp:2271`).

Our server now counts an empty answer to a write as failed, so the dropped value is visible.

## 8. `GetDetailsOfElements`: the filter also returns zone stamps

**Send:** `{"filter": {"types": ["Object"]}, "fields": ["id"]}`

**Returns:** 429 elements. `GetElementsByType` with `Object` returns 369 in the same project. The other 60 are the stamps of the zones.

**Why it matters:** `GetElementsByType` and `GetElementsByCriteria` leave out objects that belong to another element, and their descriptions say so. This command returns them and does not say it. In the agent tests of 24 December 2026 this caused more wrong answers than anything else: agents counted one object too many in every room, or reported the stamps as equipment without a code. The stamps have `ownerElementType: "Zone"`, but nobody looks for that.

**Fix:** leave them out here too, unless they are asked for. At least describe it.

## Small improvements

- **`level` of slabs has two meanings:** in `CreateSlabs` it is the absolute height, in the details of a slab it is relative to the storey (`zCoordinate` is the absolute height). Two test agents copied `level` from one to the other, and the slab of storey 1 ended up on the ground. The description of either field could say which one it is.
- **`DeleteNavigatorItems`:** it accepts `dryRun`, but the answer does not say that it was a dry run, as other delete commands do.
- **`MoveDesignOptionsToAnotherSet`:** a missing `setName` gives two results for one item, because a `continue` is missing (`DesignOptionCommands.cpp:1669`). The schema requires the name, so this only happens without schema validation.
- **Property without availability:** a property created with an empty `availability` cannot be written on any element. The write error only says it is read-only. The schema description could warn about this.
- **Collision flags:** `hasBodyCollision` and `hasClearenceCollision` in `GetCollisions` have no description. The spelling "Clearence" is kept on purpose for compatibility.

## Checked, not bugs

- **`CreateZones` and `floorIndex`:** when the demo building was made, the upper zones landed on the ground floor. I could not repeat it: in the floor plan and in 3D, with one floor or both in a call, every zone was created on the right floor.
- **`SaveCurrentWindowAsImage`:** it is refused on this computer because Archicad runs in demo mode, which cannot save.
- **The "Information" dialog after creating a wall:** it blocks all calls until someone closes it. Tapir already has `SetDialogAutoClose` for this. I have not tried it on this dialog.

## How the schema check was done

I sent 192 read commands to the demo project and compared the raw answers with Tapir's own schemas. Only numbers 1 and 5 contradicted them. 15 commands answered with an error, so their normal answer was not checked. Commands that need more input than a list of elements were not included.
