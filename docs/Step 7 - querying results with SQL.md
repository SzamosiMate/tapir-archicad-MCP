# Step 7 in detail: querying results with SQL

This expands Step 7 of the [implementation plan](Implementation%20plan%20for%20reusable%20MCP%20job%20handles.md): one new tool, `result_transform`, that runs a read-only SQL query over retained results and stores the answer as a new result handle.

**Status: built.** The code is in `results/tables.py`, `results/query.py` and `tools/custom/result_tools.py`. This document explains the reasons behind it.

## 1. Goal

Most follow-up work on results is schedule work: match, filter, number, compare, clean up and total. Typical cases:

- copy a property to another property of the same elements;
- copy a property between elements that share a value, such as a zone and the walls with the same apartment ID;
- total areas per material or per zone;
- find duplicates, missing values, or changes since an earlier read.

SQL already expresses all of this and agents already know it, so we do not design a transformation language. SQLite ships with Python and needs no new dependency.

**Division of work**

| Part | Does | Does not |
|---|---|---|
| Archicad commands | Read, write, find spatial relations | |
| Reference in a command | Point at stored data: `$handle` and `path` | Transform anything |
| `result_transform` | Build a new list from earlier results | Contact Archicad |
| Batch logic inside a command call | Send only complete items, put outcomes back in place | Appear in the agent's view |

## 2. The agent's view

### 2.1 Read by handle

`walls` and `zones` are each read by GetPropertyValuesOfElements with `resultMode: "handle"` and `useSIUnits: true`, for the properties Apartment ID and Fire Rating.

### 2.2 Query

```json
{"name": "result_transform", "arguments": {
  "tables": {
    "walls": {"$handle": "result:9f2c…", "entryNames": ["apartment", "fire"]},
    "zones": {"$handle": "result:71aa…", "entryNames": ["apartment", "fire"]}},
  "sql": "select w.`elementId.guid`, 'FC2931BE-…' as `propertyId.guid`, z.fire as `propertyValue.value` from walls w left join zones z on z.apartment = w.apartment order by w.row"}}
```

Each table looks like a schedule, with one row per element:

| row | elementId.guid | apartment | fire | error |
|---|---|---|---|---|
| 0 | W0 | A1 | *null* | fire: no value |
| 1 | W1 | A2 | 30 minutes | *null* |
| 2 | W2 | *null* | *null* | Element not found |

Response:

```json
{"status": "completed", "resultHandle": "result:c04d…",
 "summary": {"kind": "query",
   "tables": {"rows": {"rows": 3, "columns": ["row", "elementId.guid", "propertyId.guid", "propertyValue.value", "error"]}},
   "sources": {"walls": 3, "zones": 2},
   "rowsWithNull": 1, "nulls": {"propertyValue.value": 1},
   "preview": [{"elementId": {"guid": "W0"}, "propertyId": {"guid": "FC2931BE-…"},
                "propertyValue": {"value": "60 minutes"}}, "…"]}}
```

`tables` describes what the new handle offers, as in every other response with a handle. `sources` counts the rows the query read.

The preview holds up to 20 rows, so small answers such as totals need no second call. Longer ones are read with `result_read`.

### 2.3 Write

```json
{"name": "archicad_call_tool", "arguments": {
  "name": "properties_set_property_values_of_elements",
  "arguments": {"port": 19723, "params": {
    "elementPropertyValues": {"$handle": "result:c04d…", "path": ["rows"]}}}}}
```

Two items are sent. The third row has a null, so it is skipped and counted as `upstream_failed` in the write handle, at its own position. Adding `"dryRun": true` previews the old and new values first.

### 2.4 Looking at the columns first

The schema of a command lists the columns it can return under `returns`, so an agent can plan its query before the first call. Where element types differ too much, such as in element details, a group like `details.…` stands for the rest. Every command response with a handle then lists its real tables under `summary.tables`, with the rows and columns of each. `select * from walls limit 5` also shows the first values.

## 3. The rules the agent has to know

These go into the tool description. There are deliberately few:

1. **One row per item.** `row` is its zero-based position. `error` says what could not be read.
2. **Names describe nesting.** `elementId.guid` is the field `guid` inside `elementId`. A name ending in `[]` holds a list as JSON, for `json_each`. The same names in the `select` build the output. Quote them with backticks.
3. **Inputs are included.** Each row starts with the input that was sent, so a result row knows its element. If an output field has the same name, it is called `result.<name>`. The schema of the command decides this, so a column has the same name and meaning in every row and every call.
4. **Name the values of a property read with `entryNames`.** Give one name per property, in the order they were read. Without names, the values stay together in the column `propertyValues[]`.
5. **Null means no value.** When the rows are passed to a command, a row containing a null is skipped and reported. Use `left join` so unmatched rows stay visible.
6. **A join can repeat rows.** If the joined value is not unique, one target can appear several times. Check that before a write.
7. **Property values are text, rounded for display.** To calculate, read them with `properties_get_typed_property_values_of_elements`. To copy them, read with `useSIUnits: true` and write the text back unchanged.
8. **Extra functions:** `num(x)`, `median(x)`, `stddev(x)`. `lower`, `upper` and `collate nocase` also handle accented letters. Text patterns and shapes came with Steps 16 and 17.

A table without rows still has the columns its command can return, so a correct query gives an empty answer instead of an error. The same goes for an optional field that no item has: it is null everywhere.

The function list in the description is generated from the same table that registers the functions, so the two cannot drift apart. An SQL error repeats the available tables and columns; an unknown function also lists the extra functions.

### Examples for the description and the docs

```sql
-- Write only what changes
select w.`elementId.guid`, 'FC29…' as `propertyId.guid`, z.fire as `propertyValue.value`
from walls w join zones z on z.apartment = w.apartment
where w.fire is not z.fire

-- Number walls per apartment: A1-W001, A1-W002
select `elementId.guid`, 'AB12…' as `propertyId.guid`,
       printf('%s-W%03d', apartment, row_number() over (partition by apartment order by row)) as `propertyValue.value`
from walls

-- Area per material
select material, count(*) as walls, sum(num(area)) as area, median(num(area)) as typical
from walls group by material order by area desc

-- Pair two lists by position
select t.`elementId.guid`, s.fire as `propertyValue.value`
from targets t left join source s on s.row = t.row
```

## 4. Test results behind the design

**Property copies** (TestProject02, Archicad 27, Tapir 3.0.0, real writes, values read with `useSIUnits: true`):

| Copy | Result |
|---|---|
| Same type (text, boolean, option set) | Unchanged |
| Length → text | Full-precision text, e.g. `0.20000000000000001` |
| Length → integer | Rounded without warning: 0.3 → 0, 2.8 → 3 |
| Option → option set without that option, text → integer | Failed for that item |
| **Undefined → text** | **Stored the text `<Undefined>` as a real value** |

The last row is why undefined values become null when the table is built. They can then never be written as text by accident.

**Display or SI values** (TestProject02, Tapir 3.1.1, same wall): Gross Volume reads as `1.11`, or `1.1106` with `useSIUnits`. Slant Angle reads as `90°`, or `90`. Without the option, totals are built from rounded values and `num` returns null for the angle.

**End to end** (TestProject02, Archicad 27, Tapir 3.1.1, `dryRun`): three walls and one invalid element were read, queried and passed to SetPropertyValuesOfElements. Three items were sent, and the fourth stayed in place as `upstream_failed`. The existing reference and projection code needed no change.

**Limits and speed** (made-up data):

| Test | Result |
|---|---|
| Lookup over 50,000 rows, including building the tables and the output | 0.3 s |
| Attaching a file, changing data, creating tables, `pragma`, loading extensions | Refused |
| Endless recursive query | Stopped at the time limit |
| 900 MB value | Refused by the size limit |
| Accidental cross join | Stopped by the time or size limit |
| Mistyped column | Error; not silently read as text once the setting in 5.3 is off |

**Name clashes:** 10 of the 73 positional commands have a field in both input and output. DuplicateAttributes shows why both must stay: its input `attributeId` is the original and its output `attributeId` is the copy.

## 5. Implementation

### 5.1 Lists inside an item

`entryNames` works on any items that hold one list, so no command needs to be declared for it: property values, typed property values, classifications and category values all have this shape. The column holds the value of the entry: the name of its chosen option, its field called `value`, or its only field. Other fields get columns such as `name.propertyValue.status`. A wrong number of names is an error that gives both counts.

### 5.2 Tables (`results/tables.py`)

- `leaves` in `results/records.py` turns an item into a table row and `item_builder` does the reverse. Only plain field names nest, so an unnamed `max(w.fire)` stays one column.
- `<Undefined>` becomes null everywhere, so it can never be written as text by accident.
- An outcome list gives rows with inputs and errors. Any other list is flattened as it is, and an object becomes one row.
- `path` may be omitted when the result has exactly one list. Otherwise the error names the lists.
- A position that was never sent keeps the input its source knows, and its `error` is `not sent`.
- When a query result is used as a table, its rows are shown as they are. Its own `row` column, if any, becomes `result.row`, and `result.result.row` if that name is taken.
- A column of lists keeps its name with `[]` where a row has null. The text `null`, or any JSON that is not a list, is refused in such a column: sent to a command, it would count as a field that was left out on purpose.
- The two commands that create classifications return their IDs in a second list. It follows the same input, so its rows show the inputs and skipped positions too. `follows_input` in the metadata says so.

### 5.3 Engine (`results/query.py`)

Every query gets its own temporary database, which is dropped afterwards. SQLite moves it to disk when it grows. The results themselves are on disk too (`results/storage.py`), and their rows are read one by one. The tables are created first; only then is the connection locked to reading.

- `num` returns null for anything that is not a finite number. SQLite's own `cast` would turn `SW-1` into 0. `median` and `stddev` read their values the same way.
- Sorting with `collate nocase` compares base letters first, so `Épület` comes before `Zóna`. `É` and `é` are equal, `E` and `É` are not.
- GUID columns ignore upper and lower case when compared. Archicad's answers and the sent inputs can write the same GUID differently, and a join would silently find nothing. The stored text is unchanged. The live test exposed this. The rule is SQLite's built-in `nocase`, because a Python function is too slow for millions of rows. The `collate nocase` of the agent's SQL is therefore run under another name.
- Limits: 60 seconds and 4 GiB by default, both settings, and 10 MB per value. Rows are not limited, because they say little about the size.
- `regexp`, `regexp_extract` and `regexp_replace` use the `regex` package. Python's own regular expressions can hang on some patterns, and neither the time limit nor another thread can stop them.

### 5.4 The result

Each output row is a slot of an ordinary batch: a row containing a null counts as not successful. This is the whole connection to the batch logic. A reference to `rows` forwards complete rows only and puts the outcomes back in place. The rows are also their own inputs, so a row that is not sent can still be identified in the write result.

### 5.5 Tool (`tools/custom/result_tools.py`)

`result_transform(tables, sql)` runs through the job store, so its result gets a handle with the usual lifetime. It always returns a handle and a preview of up to 20 rows or 8 KB. A completed job in the `archicad_get_job` list shows its `resultHandle`, so a result that was returned directly can be queried too.

### 5.6 Simplify command references

Done. A reference has only `$handle` and `path` and inserts items unchanged, except that a `Get` command leaves out fields it does not take and reports them (added later). `result_read` takes one path. Two things now need a query, so the tool description and the refused call point to `result_transform`:

- The elements that were written successfully: ``select `elementId.guid` from written where error is null``.
- Details used as elements: ``select `elementId.guid` from details``.

## 6. Limits we accept

- **Geometry only in plan.** Shapes are flat outlines. Archicad finds relations in 3D (GetRelationsOfElements, GetConnectedElements, GetCollisions, bounding boxes); SQL joins the pairs.
- **No fuzzy matching.** The agent decides and passes a small mapping table with `values`.
- **No steps between Archicad calls,** and no columns that depend on the data.
- **Joining on a key that is not unique multiplies rows,** so one element could be written twice. The row counts show it.
- **Optional fields cannot be left empty per row.** A null skips the row, so rows with different fields need separate queries.
- **SQLite returns true and false as 1 and 0.** The command's own validation turns them back where it expects a boolean.

## 7. Open questions

1. **Duplicate targets.** Should a property write reject two rows for the same element and property? I suggest waiting until it causes a real problem.
2. **Typed reads.** Settled: `entryNames` works for GetTypedPropertyValuesOfElements too, and gives real numbers.
3. **DuckDB** has regular expressions, lists and booleans built in, at the cost of a dependency. The tool's interface would stay the same, so this can wait for evidence that agents need it.
