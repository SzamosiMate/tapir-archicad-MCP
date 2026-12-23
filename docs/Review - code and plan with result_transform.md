# Review: code and plan with `result_transform`

The branch is rebased on 0.8.1 / Tapir 3.1.0. This reviews the existing code and the [plan](Implementation%20plan%20for%20reusable%20MCP%20job%20handles.md) now that results are transformed with SQL ([Step 7](Step%207%20-%20querying%20results%20with%20SQL.md)). Section 1 is implemented; the rest is not.

**The idea behind most of it:** three tools with one job each.

| Tool | Job |
|---|---|
| Reference in a command | Insert stored data as it is, without failed items |
| `result_read` | Show raw stored data |
| `result_transform` | Everything else: filter, reshape, join, count, list errors |

## 1. Simplify the existing code (done)

I built A, B and most of C in a throwaway copy: 7 files, about 170 lines fewer. The unit tests passed except four, which test the removed features or build the old class directly. Five more were skipped because they use removed read options.

### A. References stop changing data

Today a reference can do two hidden things: `view: "inputs"` swaps the results for the inputs that were sent, and forwarding GetDetailsOfElements strips each item down to its `elementId`. Both are transformations.

Remove both, with `input_identity_fields` (10 commands) and `output_identity_fields` (1 command). Step 7 planned to keep the second one. I now think it should go too, because it is an exception the agent cannot see.

Cost: using a list of details as elements takes one query. Without it, the call is refused and nothing is sent. That error should mention `result_transform`.

### B. `result_read` becomes a path and a continuation

Remove the `successes`, `errors` and `inputs` views, index lists and ranges, and multiple paths. `reading.py` goes from 215 to 128 lines.

The SQL version is more useful. The `errors` view shows only the error, while a query also shows which element it belongs to:

```sql
select row, `elementId.guid`, error from written where error is not null
```

`result_read` stays for images, long texts and deeply nested data.

### C. Internal clean-up

- `Axis` and `Batch` become the same thing once A is done, so one class remains.
- The `filtered` state goes. Nothing creates it: a `where` returns a new, shorter list. Only `upstream_failed` can leave a gap.

## 2. Simplify Step 7 before building it

### D. A smaller contract for property reads

The plan stores the submitted properties and adds a contract with two field names, only to name the columns. The caller names them already, so the metadata only has to say which field holds the values:

```python
Positional("elements", "propertyValuesForElements", ("ErrorItem",), cells="propertyValues")
```

A wrong number of names still gives a clear error: "3 properties were read, 2 names given".

This also removes the planned cell counts and per-column error groups from the read's summary. The transform response already counts nulls per column.

### E. No separate call without `sql`

`select * from walls limit 5` returns the same columns and first rows.

## 3. Add or change

### F. Report skipped rows for every command (the important one)

Step 7 promises that a row with a null is skipped and reported at its position. That is only true for the 76 commands with declared alignment. I tested three rows, one of them incomplete:

| Command | Sent | Reported |
|---|---|---|
| SetRenovationStatusOfElements (aligned) | 2 | 3 items, 1 `upstream_failed` |
| ModifyWalls (not aligned) | 2 | **2 items, nothing about the third** |

Results of such a command also have no input columns, so a failed row cannot say which element it was.

1. **Safety net:** when an unaligned command receives a list with skipped rows, its summary says how many were not sent. This is a few lines.
2. **Alignment is the default (decided).** Tapir's repo rule is that a command answers every input item in order, with an error for a failed one. The metadata should follow that rule instead of asking for proof per command. The 389 unaligned Tapir commands that take one list and return one list become aligned, and the review only looks for exceptions, such as GetCollisions. About 220 already look ordered in a scripted check of the Tapir 3.1.0 source. Start with the 13 where the script found an item that may be skipped without an answer. An exception keeps its outcome list and gets a short reason. Update the command metadata skill to the same rule.

### G. Make inline results reusable (decided)

A small result is returned inline without a handle, although the server keeps it. To query it, the agent has to read it again. Add `resultHandle` to completed jobs in the `archicad_get_job` list.

### H. Calculate with SI values (decided)

Already added to Step 7. Without `useSIUnits`, a volume reads as `1.11` instead of `1.1106`, so totals would be built from rounded numbers.

## 4. Parts of the plan that become unnecessary

| Part | Why |
|---|---|
| Step 9: errors grouped by column, cell counts | Null counts in the transform response (D) |
| Step 10: views, ranges, several paths | Queries (B) |
| P1: `result_describe` | Output schemas, plus `select * … limit 5` |
| P1: text search and sampling in `result_read` | `like`, `limit` |
| P2: relations between populations | Joins |

Still needed: alignment and projection (F makes them more important), size limits, grouped errors in the handle summary, retention, and `result_export` later. A query result is already a flat table, so exporting it becomes simple.

## 5. Looked at and left out

- **GetElementTable** returns type, layer, story and properties in one table, which looks ideal for SQL. Its values are display text, rounded, with an empty string for "no value". It suits showing data, not calculating or copying.
- **GetTypedPropertyValuesOfElements** gives real numbers and a proper undefined status, but its values cannot be written back directly. It would fit contract D later.
- **`elements_query`** stays as it is. It searches Archicad; `result_transform` works on data already read.

## 6. Suggested order

1. A, B, C: simplify the existing code. **Done.**
2. F1 and G: the safety net and the handle in the job list.
3. Step 7 with D and E.
4. F2: make alignment the default and look for exceptions. It can also come before step 3, since the two do not depend on each other.
