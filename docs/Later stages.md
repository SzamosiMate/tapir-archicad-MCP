# Later stages

The plan once listed a P1 and a P2 stage. This is the reassessment after results became tables for SQL. Three additions were accepted and are Steps 13 to 15 of the [implementation plan](Implementation%20plan%20for%20reusable%20MCP%20job%20handles.md). The rest is dropped. Nothing here is built yet.

| | Decision |
|---|---|
| Export to a file, and tables from a file | **Accepted**, Step 13 |
| Text patterns in SQL | **Accepted**, Step 14 |
| Polygon functions in SQL | **Accepted**, Step 15 |
| Typed property reads | Already work |
| DuckDB, provenance reports, Polars, labels, longer retention | Dropped |

## 1. Export and import (Step 13)

**The gap:** SQL can build a complete door or room schedule, but the only way out is through the agent. A schedule with 2,000 rows of 100 characters is about 50,000 tokens to read, and the agent has to write the same amount again to make a file of it. In the other direction, a room program from Excel has to be copied row by row into the query.

**Export:** one small tool, `result_export(table, file)`.

- `table` is the same `{"$handle", "path", "columns"}` as in a query.
- The file ending decides between `.csv` and `.json`.
- The answer is the path and the number of rows.
- An existing file is only replaced with `overwrite: true`.
- CSV is written so that Excel shows accented letters correctly.

**Import:** a table of a query may be a file instead of a handle: `"program": {"file": "C:/…/rooms.csv"}`. No new tool is needed, and the query works as before. Values arrive as text, as property values do, so `num(x)` is used to calculate.

Both use Python's standard library. Excel files and Parquet would need a new dependency and are not included.

**To confirm when building:** which servers may use files. A local server gives the agent nothing it could not usually do itself. An HTTP server would let a remote client read and write files on the server's computer. Proposal: allow both only for local (stdio) servers, and refuse them over HTTP unless the server is started with an option that allows it.

## 2. Text patterns (Step 14)

**The gap:** Archicad data is full of codes such as `REI 60`, `Conc. C25/30` and `A-101a`. Splitting at a fixed character is easy in SQLite. Finding "the first number" takes a recursive query of 300 characters, which is hard to write and to check.

| Function | Example | Result |
|---|---|---|
| `x regexp pattern` | `id regexp '^W[0-9]+-'` | true or false |
| `regexp_extract(x, pattern)` | `regexp_extract('REI 60', '[0-9]+')` | `60` |
| `regexp_replace(x, pattern, new)` | `regexp_replace('A-101a', '[a-z]$', '')` | `A-101` |

They also cover natural sorting: `order by num(regexp_extract(name, '[0-9]+'))` puts `Room 2` before `Room 10`.

**One new dependency, `regex`:** Python's own `re` cannot be stopped. A bad pattern on a text of 32 characters was still running after 6 seconds, and it would block the whole server. `regex` has a built-in time limit, is about 0.3 MB, needs no other package, and has ready-made builds for Windows, macOS and Linux.

## 3. Polygons (Step 15)

**The gap:** "Which zone is this object in?" and "How large is this outline?" are possible in plain SQL, but take about 380 and 260 characters of geometry that an agent can easily get wrong.

| Function | Result |
|---|---|
| `polygon_area(points)` | area of an outline |
| `polygon_contains(points, x, y)` | whether a point is inside |

`points` is a list column as Archicad returns it, such as `polygonOutline[]`: a list of `{"x", "y"}`.

**Tested** with 2,000 points in 200 zones: 0.8 s in plain SQL, 0.4 s with a function, all 2,000 correct both ways.

**Curved edges and holes:** Tapir lists arcs next to the points, in the same form almost everywhere (`polygonArcs[]`). They should be an optional last argument, because ignoring them silently would give wrong areas. Holes are separate polygons, so a query can subtract them.

**Not used:** SQLite's own polygon functions exist only in some builds. The Python installed by uv has them, the one from python.org does not.

Real overlaps between elements stay the job of Archicad's `GetCollisions` and `GetRelationsOfElements`.

## 4. Dropped

| Idea | Why |
|---|---|
| Typed property reads as a separate feature | They already work. `GetTypedPropertyValuesOfElements` has the same shape as any other read, so `columns` names its entries: volume `19.6155`, where the display read gives `19.62`. |
| DuckDB instead of SQLite | In 86 queries written by test agents, none failed for a missing function. Its main advantage, text patterns, comes with Step 14. |
| Provenance and lineage reports | Every table row keeps the input that was sent and its own error. A `join` over the handles of a chain is the report. |
| Python adapters such as Polars | An exported file opens in Polars, pandas and Excel. |
| Labels, longer retention, explicit release | Tables get their names in the query. Results live 24 hours, and the tests never needed longer. |
| Leaving a field out for some rows | Two queries do the same, without a second meaning of "no value". |
| Refusing two rows for the same target | The row counts of the query show it. |
| Comparing similar names | Deciding that `Conc. C25` means `Beton C25/30` is the agent's job. |

One thing outside this list: 27 commands have input schemas over 20 KB. This is not about results, and it is undecided.
