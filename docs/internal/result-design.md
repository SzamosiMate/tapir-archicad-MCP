# Design of results and SQL

This explains why results are stored, reused, and queried the way they are. For how to use them, see [Results and SQL](../results-and-sql.md).

## Three tools with one job each

| Part | Does | Does not |
| --- | --- | --- |
| Reference in a command: `$handle` and `path` | Inserts stored data as it is, without failed items | Transform anything |
| `result_read` | Shows raw stored data | Filter, count, or list errors |
| `result_transform` | Everything else: filter, join, reshape, count, total | Contact Archicad |

Most follow-up work on results is schedule work: match, filter, number, compare, clean up, and total. SQL already expresses all of this and agents already know it, so there is no transformation language of our own.

There are two public handle types. A `job:…` handle identifies an execution, and a `result:…` handle identifies its finished output. Both point into the same job record and expire together.

## Where things are

| File in `src/tapir_archicad_mcp/` | Job |
| --- | --- |
| `command_metadata.py`, `results/contracts.py` | What each command promises about its lists, and how its result is best delivered |
| `command.py` | What is known about one command: its models, its metadata, and its schemas |
| `jobs.py` | Runs commands independently of requests, and keeps their results |
| `execution.py` | Sends a prepared call to Archicad, whole or in parts, one at a time |
| `results/references.py`, `results/extra_fields.py` | Replace references with stored data before validation |
| `results/normalize.py` | Puts outcomes at their input positions and counts them |
| `results/storage.py` | Keeps results on disk |
| `results/delivery.py`, `results/budget.py` | Decide between inline and handle, and write the summary |
| `results/reading.py` | `result_read` |
| `results/records.py`, `results/tables.py` | Turn items into table rows and rows into items |
| `results/query.py`, `results/database.py` | Run one query in a temporary database |
| `results/sql_functions.py`, `results/shapes.py` | The functions added to SQLite |
| `results/files.py` | Excel, SQLite, and CSV files |
| `results/parts.py` | Split large reads |

## Alignment

**Input order is the default.** A Tapir command answers every item of its input list in order, with an error for a failed one. The metadata declares this as `positional`. Commands that return subsets, reorder their answer, or answer several lists at once are exceptions and give a `reason`. The preflight refuses an exception without one.

**Only complete items are sent, and outcomes are put back in place.** For example, 100 successful and 10 failed items are passed to a write, and 15 of the 100 fail. The result has 110 positions: 85 successful, 15 failed, and 10 `upstream_failed`. The positions are internal. Data and schemas keep the shape of the command, except for a `skipped` marker at a position that was never sent.

**Nothing is dropped silently:**

- If a list is not aligned with the results, its incomplete rows are counted under `notSent`.
- If a command matches two lists with each other by position, incomplete rows are refused. The metadata names these lists as `paired_inputs`.
- If a command returns the wrong number of results, it has already run. So its answer is kept with a warning, without matching it to the inputs, and always delivered as a handle.

**Known limit:** a command with several independent input lists aligns only one of them. The others are counted under `notSent`. Examples are `MoveAttributesAndFolders`, `ModifyLibraryList`, and `ChangeSelectionOfElements`.

**What follows from the shape of a result is not in the metadata:** tables, notices, item errors, and column names. This keeps the maintained table small.

## Tables

- One row per item: `row`, the input that was sent, the fields of the result, and `error`.
- The schema of the command decides the column names, not the data, also for named entries. So a column has the same name in every row and every call that sends a list, and an empty list keeps its columns.
- A call with a filter instead of a list sends no items, so its result fields need no `result.` in front.
- A result field with the name of a sent one is called `result.<name>`. Both have to stay: in `DuplicateAttributes`, the input `attributeId` is the original and the output `attributeId` is the copy.
- A position that was never sent keeps its input, so the row still says which element it was.
- `entryNames` works on any items that hold one list. No command has to be declared for it.
- A column whose name ends in `[]` accepts a list or null. Anything else is refused, because a command could read it as a field that was left out on purpose.
- The rows of a query are an ordinary batch. A row with a null counts as not successful, and this is the whole connection to the alignment above.
- A reference never inserts a null. A command would read it as a field that was left out: a missing classification item removes the classification, and a missing `dryRun` writes.

**`<Undefined>` becomes null** when the table is built. A copy to a text property would otherwise store the text `<Undefined>` as a real value. This and the other rules for property values come from real writes in Archicad, read with `useSIUnits: true`:

| Copy | Result |
| --- | --- |
| Same type (text, boolean, option set) | Unchanged |
| Length to text | Full precision, such as `0.20000000000000001` |
| Length to integer | Rounded without warning: 0.3 becomes 0 |
| Option to an option set without that option, text to integer | The item fails |

Without `useSIUnits`, a volume reads as `1.11` instead of `1.1106`, and an angle as `90°`.

## Storage

Every result has a temporary SQLite database of its own. Each item of a list is a row with its position, whether it succeeded, its input, and the item as JSON.

- SQLite keeps a small database in memory, moves a growing one to the temporary folder, and deletes the file when it is closed, even if the server is killed. So there is nothing to clean up after a crash.
- A result that expires during a query stays until the query ends.
- The limit is the total size, because rows say little about it. When it is reached, the oldest results are removed. A single result that does not fit is refused, and the error says that the command has already run.
- The whole list has to be in memory at two moments: when the answer of Archicad arrives, and when a result is passed to a command.

Measured with 200,000 elements and five properties:

| | In memory | On disk |
| --- | --- | --- |
| Memory of the result | 584 MB | About 15 MB, and 63 MB on disk |
| Extra memory of a query | 609 MB | About 5 MB |
| Total per value, including building the table | About 15 s | 4 s |

Building tables in pure SQL would be about ten times faster, but would need a second set of rules for names, nulls, and errors.

## Large reads

Archicad answers a call in one piece. A read of more than 5,000 items is therefore sent in parts, and each part is stored as it arrives (`results/parts.py`, and `archicad_lock` in `request_lifecycle.py`).

**What is split:** Commands that only read, answer in input order, and return nothing but that list. 204 commands qualify. The metadata says which ones only read (`only_reads`), because the name does not always tell: `GetDefaultDesignOption` creates a temporary slab. Writes are never split, because every call is one undo step.

**All parts are sent at once.** Archicad runs one command at a time and lets the others wait, and nobody can edit the project while it works. So if all parts are waiting before the first one is done, only a command that arrives between them can change the project.

- This server sends one command at a time to each Archicad, or all parts of one read, so its own commands cannot come between them. A lock does this. Letting ordinary commands wait in Archicad's queue instead would be faster, but only for calls that are made at the same time: 20 small reads took 0.18 s instead of 0.54 s, and 20 reads of 100 elements 2.9 s instead of 3.5 s.
- Commands of other programs can slip in while the parts are being sent. This is accepted.
- A waiting command cannot be taken back, even if its sender disconnects. So a long read cannot be cancelled.
- There are never more than 1,000 parts, the longest queue that was tested. A longer list gets larger parts.

| Read, on a small demo project with repeated walls | Time | Memory |
| --- | --- | --- |
| 20,000 elements × 20 properties, one call | 7.6 s | 343 MB |
| The same in 4 parts | 5.6 s | 166 MB |
| 200,000 × 5 in 40 parts | 20 s | About 540 MB |

Parts of 5,000 cost no speed. Asking for many properties at once matters more: 5,000 elements gave 13,000 values per second with one property, and 77,000 with 20. Calculating measures, such as areas, takes longest.

**Still open:** the size of the parts has not been checked on a large real project.

## Query engine

Every query gets its own temporary database. The tables are filled first, and only then is the connection locked to reading. Attaching files, changing data, `pragma`, and extensions are refused.

- `num` returns null for anything that is not a finite number. The `cast` of SQLite would turn `SW-1` into 0.
- GUID columns use the built-in `nocase`, because Archicad and the sent inputs can write the same GUID differently. A Python function would be too slow for millions of rows, so the accent-aware `collate nocase` of the query runs under another name.
- `regexp` uses the `regex` package. The `re` module of Python cannot be stopped: a bad pattern on 32 characters still ran after 6 seconds, and would block the whole server.
- One call of a slow function cannot be interrupted, so the time limit applies after it returns. The same goes for opening an Excel file. Its rows are checked one by one, also the empty ones.
- The function list in the tool description is generated from the code that registers the functions.

A lookup over 50,000 rows takes 0.3 s, including building the tables.

## Shapes

Names follow PostGIS, and Shapely does the calculation. A shape is text in the form Archicad uses, so a result can go straight into a command such as `CreateSlabs`.

**Arcs stay arcs.** Shapely knows only straight lines, and a slab with hundreds of short edges cannot be edited well in Archicad. Every function turns arcs into lines at most 0.1 mm from the curve and remembers their circles. Afterwards, an edge becomes part of an arc again if both its ends and its middle lie on one of these circles. This also works for an arc that was cut, and leaves alone shapes that were drawn with many short lines.

- `outline` needs all three arguments, so that arcs cannot be forgotten silently.
- An outline that has no area or crosses itself is null, like an empty overlap.
- Shapely's `grid_size` of 0.0001 mm lets neighbors with a shared edge merge. Without it, 803 of 1,000 pairs with a curved shared edge did not.
- Holes and pieces with an average width of up to 0.1 mm are left out. They come from neighbors that divide a shared arc differently.
- A ring with fewer than three corners, such as a circle, gets its longest arc halved, because Tapir asks for three.

**Tested** with 3,000 random operations on turned shapes with arcs, none further than 0.2 mm from the result of Shapely. 12 results were created as slabs and read back with the same corners and arcs, and areas within 0.01 m².

| | Time |
| --- | --- |
| 2,000 points in 200 zones | 0.5 s |
| 20,000 points in 200 zones | 4.8 s |
| 200 zones against each other, overlaps | 0.1 s |
| 5,000 separate shapes into one | 7 s |

SQLite's own polygon functions are not used, because the Python of python.org does not have them.

## Files

- Column names are written as they are, so a loaded table can be passed to a command. All columns except `row` are written, and `error` only if there is one.
- Text stays text in Excel: `001` keeps its zeros, and a text starting with `=` does not become a formula. Dates are read as text such as `2026-12-24`.
- A formula without a calculated value, and a text that Excel would cut off, are errors instead of changed values.
- If saving fails, the old file stays as it was. A file that another save creates in the meantime is not replaced either.
- Large joins to a `.db` file of another program can run into the time limit, because its GUID columns do not ignore upper and lower case.
- Files are refused over HTTP, because a remote client would read and write on the server's computer. An option that allows one folder can be added when someone needs it.

| | Time |
| --- | --- |
| Totals over a `.db` file with 3 million rows | 1.3 s |
| Join of 100,000 elements with that file | 2 s |
| Save and read 100,000 rows with 5 columns as `.db` | 0.2 s, under 0.1 s |
| The same as `.csv` | 0.4 s, 0.5 s |
| The same as `.xlsx` | 7 s, 9 s |

## Accepted limits

- **Optional fields cannot be left empty per row.** A null skips the row, so rows with different fields need separate queries. A second meaning of "no value" would be harder to explain.
- **A join on a value that is not unique repeats rows,** so one element could be written twice. The row counts show it.
- **No columns that depend on the data.** Turning a list into a grid needs `max(case …)`.
- **SQLite returns true and false as 1 and 0.** The validation of the command turns them back where it expects a boolean.
- **27 commands have input schemas over 20 KB.** This is undecided.

## Considered and left out

| Idea | Why |
| --- | --- |
| A result type for the grid of elements and properties | A property read is a table with one column per property. |
| References that transform data | An agent cannot see such exceptions. A short query does the same. |
| DuckDB instead of SQLite | In 86 queries by test agents, none failed for a missing function. It adds 16 MB. |
| Parquet files | 16 to 31 MB of extra packages. DuckDB can convert a saved CSV or SQLite file. |
| Google Sheets, Postgres, and similar | Other servers do this. A saved file is the meeting point. |
| Comparing a table with the project and writing the differences | It is a query: 500,000 rows took 0.16 s. |
| Reports about where a value came from | Every row keeps its input and error. A `join` over the handles is the report. |
| Labels and longer retention | Tables get names in the query, and lasting data is saved to a file. |
| Comparing similar names | Deciding that `Conc. C25` means `Beton C25/30` is the job of the agent. |
