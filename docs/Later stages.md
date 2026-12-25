# Later stages

The plan once listed a P1 and a P2 stage. This is the reassessment after results became tables for SQL. The accepted additions are Steps 13 to 17 of the [implementation plan](Implementation%20plan%20for%20reusable%20MCP%20job%20handles.md). The rest is dropped. All of them are built.

| | Decision |
|---|---|
| Results on disk, with limits in bytes and time | **Built**, Step 13 |
| Save and load tables: SQLite, Excel, CSV | **Built**, Step 14 |
| Split large reads | **Built**, Step 15 |
| Text patterns in SQL | **Built**, Step 16 |
| Polygon functions in SQL | **Built**, Step 17 |
| Typed property reads | Already work |
| DuckDB, provenance reports, Polars, labels, longer retention | Dropped |

## 1. Large results and files (Steps 13 to 15)

### 1.1 Results on disk (Step 13)

**The gap before it was built:** a query could return 200,000 rows, but memory ran out long before that mattered. Rows are also a poor measure: 1,000 × 1,000 is far more data than 40,000 × 2. A real project had 2 million elements in 8 files, with 40 to 60 million property values.

| Test | Values | Memory | Time |
|---|---|---|---|
| Before: 200,000 elements × 5 properties | 1 million | 584 MB, and 609 MB more for a query | 14.6 s to build the table, 0.8 to 1.9 s to query |
| Same data as JSON rows in a SQLite file | 1 million | 3 MB, and a file of 137 MB | 1.9 s to store |
| Building a query table from that file with today's Python rules | 1 million | 141 MB | 4.9 s |
| The same in pure SQL | 1 million | 5 MB | 0.5 s |
| Bare values in a SQLite file | 4 million | 3 MB, and a file of 110 MB | 5 s to load, under 1 s per query |

These are the tests that led to the design. The results of the finished step are in the plan. It uses the Python rules, because a second set of rules in SQL could drift apart from them. If 4 seconds per million values turns out to be too slow, the SQL way is ten times faster.

**SQLite's own limits:** 2,000 columns per table, 10 attached files, one writer at a time, and no shared use over a network drive.

### 1.2 Save and load (Step 14)

**The gap:** SQL can build a complete schedule, but the only way out is through the agent. 2,000 rows of 100 characters are about 50,000 tokens to read, and as many to write again. In the other direction, a room program from Excel has to be copied into the query row by row.

**Uses:** checking and editing values in Excel before they are written to elements, data for dashboards, and passing data to other programs. The server only reads and writes the files. Everything around them belongs to other tools.

**Excel only when a person opens it.** That also settles formulas: Python can read only the value that Excel stored when the file was saved. A file made by a script and never opened has none.

**Which formats do other tools read?**

| Format | Read by |
|---|---|
| CSV | Practically everything. The common language, but without types |
| Excel | Power BI and many office tools. Some data servers for agents leave it out |
| Parquet | Data tools: DuckDB, Polars, Power BI. Keeps the types, best for very large tables |
| SQLite | DuckDB and most programming languages. Power BI probably needs a driver |
| Google Sheets | The servers for agents take values from the agent, not a file |

Parquet is left out for now, because it needs 16 to 31 MB of extra packages. DuckDB can turn a saved CSV or SQLite file into Parquet.

### 1.3 Splitting large reads (Step 15)

**The gap before it was built:** one call for 200,000 elements meant one very large answer that had to fit into memory, and an error lost all of it. In the large project, reading took by far the longest.

Measured with `GetPropertyValuesOfElements` on a small demo project, the same walls repeated:

| Call | Speed |
|---|---|
| 5,000 elements × 1 property | 13,000 values per second |
| 5,000 × 20 | 77,000 |
| 5,000 × 50 | 91,000 |
| 1,000 × 20 | 68,000 |
| 20,000 × 20 | 78,000 |

- **Parts of 5,000 cost no speed.** Asking for many properties at once matters more.
- **Waiting commands are faster than single ones** (1.4 s instead of 2.1 s for two). Archicad runs one command at a time, but it starts the next one while it still packs and sends the previous answer.
- **The queue is long enough for all parts.** 50 large reads and 1,000 small commands were sent at once. About 1,035 of them were waiting at the same time, for up to 37 seconds, and all were answered.
- **The order is the order of arrival.** A write sent 10 to 20 milliseconds after twelve large reads ran before the last two of them, because a large request takes longer to arrive.
- **A waiting command cannot be taken back.** A write still ran after its sender had disconnected.
- **188 commands can be split** by the rule in Step 15, among them property values, details, classifications and GDL parameters.

The large project was read regularly in about 2 hours on 2 computers. That job had several steps, of which reading the properties was the longest, so it says little about the speed of a single read. Measures are the slow part: on the demo project, 20 lengths, areas or volumes of 3,000 elements took about 4 seconds, and 20 angles 1 second. Reading them without conversion to text took just as long, so the time seems to go into calculating them. The defaults have to be checked on a large project.

## 2. Text patterns (Step 16)

**The gap:** Archicad data is full of codes such as `REI 60`, `Conc. C25/30` and `A-101a`. Splitting at a fixed character is easy in SQLite. Finding "the first number" takes a recursive query of 300 characters, which is hard to write and to check.

| Function | Example | Result |
|---|---|---|
| `x regexp pattern` | `id regexp '^W[0-9]+-'` | true or false |
| `regexp_extract(x, pattern)` | `regexp_extract('REI 60', '[0-9]+')` | `60` |
| `regexp_replace(x, pattern, new)` | `regexp_replace('A-101a', '[a-z]$', '')` | `A-101` |

They also cover natural sorting: `order by num(regexp_extract(name, '[0-9]+'))` puts `Room 2` before `Room 10`.

**One new dependency, `regex`:** Python's own `re` cannot be stopped. A bad pattern on a text of 32 characters was still running after 6 seconds, and it would block the whole server. `regex` has a built-in time limit, is about 0.3 MB, needs no other package, and has ready-made builds for Windows, macOS and Linux.

## 3. Polygons (Step 17)

**The gap:** "Which zone is this object in?" and "How large is this outline?" are possible in plain SQL, but take about 380 and 260 characters of geometry that an agent can easily get wrong. Overlaps, merged outlines and distances are not practical in SQL at all.

| Function | Result |
|---|---|
| `outline(points, arcs, holes)` | a shape from Archicad's lists |
| `st_area(shape)` | area |
| `st_contains(shape, x, y)` | whether a point is inside |
| `st_distance(shape, x, y)`, `st_distance(shape, shape)` | distance, for example to find the nearest zone |
| `st_intersection(a, b)`, `st_difference(a, b)` | the overlap, or what is left after cutting |
| `st_union(shape)` | the merged shape of a group of rows |

The names come from PostGIS, so agents already know them.

**New dependency, Shapely:** together with NumPy about 14 MB to download and 50 MB installed. Ready-made builds exist for Windows, macOS and Linux.

**Curved edges:** Shapely knows only straight lines. A shape with hundreds of short edges cannot be edited well in Archicad, so the arcs have to come back. There are three ways to do that:

| | An arc that was not touched | An arc that was cut |
|---|---|---|
| Remember the points of every arc and look for the same points in the result, as the script "Create floors from zones" does | restored | refused |
| Guess arcs from the points alone | restored | restored, but a real polygon with many corners could turn into a circle |
| **Chosen:** remember the circle of every arc, and look for edges that lie on it | restored | restored |

**Tested:**

- 3,000 random unions, differences and intersections of turned shapes with arcs, with a prototype: all correct, none further than 0.2 mm from Shapely's result, at most 13 corners.
- 12 results were created as slabs in Archicad and read back: the same corners and arcs as sent, and the areas within 0.01 m². They include cut arcs, circles, a round hole, and neighbours that share a curved edge.
- With the finished tools, two slabs with arcs and a round hole were merged, a third one was cut out of them, and the result was written back as one slab with 8 corners, 3 arcs and its hole.
- In these tests, areas differ from Archicad's by at most 0.01 m². For a quarter circle that can be calculated by hand, `st_area` was 0.0005 m² off and Archicad 0.003 m².
- 2,000 turned pairs of neighbours, half of them with a curved shared edge, merged into one outline with four corners. Without `grid_size`, 803 of the 1,000 curved ones did not.

| Speed | |
|---|---|
| 2,000 points in 200 zones | 0.5 s |
| 20,000 points in 200 zones | 4.8 s |
| 200 zones against each other, overlaps | 0.1 s |
| 4,900 neighbours into one shape | 0.8 s |
| 5,000 separate shapes into one | 7 s |

For larger models, match by storey first, so that fewer pairs are compared.

**Not used:** SQLite's own polygon functions exist only in some builds. The Python installed by uv has them, the one from python.org does not.

Real overlaps between elements stay the job of Archicad's `GetCollisions` and `GetRelationsOfElements`.

## 4. Dropped

| Idea | Why |
|---|---|
| Typed property reads as a separate feature | They already work. `GetTypedPropertyValuesOfElements` has the same shape as any other read, so `entryNames` names its entries: volume `19.6155`, where the display read gives `19.62`. |
| DuckDB instead of SQLite | In 86 queries written by test agents, none failed for a missing function. Its main advantage, text patterns, comes with Step 16. For very large tables it would be faster, but SQLite was fast enough with 4 million values, and DuckDB adds 16 MB. |
| Provenance and lineage reports | Every table row keeps the input that was sent and its own error. A `join` over the handles of a chain is the report. |
| Python adapters such as Polars | A saved file opens in Polars, pandas and Excel. |
| Labels, longer retention, explicit release | Tables get their names in the query. Data that has to last is saved to a file (Step 14). |
| Connections to Google Sheets, Postgres and similar | Other servers and packages do this. The files of Step 14 are the meeting point. |
| IFC conversion | Archicad exports IFC itself. |
| Comparing with a saved table and writing the differences | It is a query: 500,000 rows took 0.16 s. A regular sync is a script on multiconn, without an agent. |
| Leaving a field out for some rows | Two queries do the same, without a second meaning of "no value". |
| Refusing two rows for the same target | The row counts of the query show it. |
| Comparing similar names | Deciding that `Conc. C25` means `Beton C25/30` is the agent's job. |

One thing outside this list: 27 commands have input schemas over 20 KB. This is not about results, and it is undecided.
