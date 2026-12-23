# Step 7 in detail: querying results with SQL

This expands Step 7 of the [implementation plan](Implementation%20plan%20for%20reusable%20MCP%20job%20handles.md): one new tool, `result_transform`, that runs a read-only SQL query over retained results and stores the answer as a new result handle.

The code below comes from a prototype that ran against this branch's result classes. It is a starting point, not finished code.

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
    "walls": {"$handle": "result:9f2c…", "columns": ["apartment", "fire"]},
    "zones": {"$handle": "result:71aa…", "columns": ["apartment", "fire"]}},
  "sql": "select w.`elementId.guid`, 'FC2931BE-…' as `propertyId.guid`, z.fire as `propertyValue.value` from walls w left join zones z on z.apartment = w.apartment order by w.row"}}
```

Each table looks like a schedule, with one row per element:

| row | elementId.guid | apartment | fire | error |
|---|---|---|---|---|
| 0 | W0 | A1 | *null* | fire: undefined |
| 1 | W1 | A2 | 30 minutes | *null* |
| 2 | W2 | *null* | *null* | Element not found |

Response:

```json
{"status": "completed", "resultHandle": "result:c04d…",
 "summary": {"kind": "query", "rowCount": 3, "rowsWithNull": 1, "nulls": {"propertyValue.value": 1},
   "tables": {"walls": {"rows": 3, "columns": ["row", "elementId.guid", "apartment", "fire", "error"]},
              "zones": {"rows": 2, "columns": ["row", "elementId.guid", "apartment", "fire", "error"]}},
   "preview": [{"elementId": {"guid": "W0"}, "propertyId": {"guid": "FC2931BE-…"},
                "propertyValue": {"value": "60 minutes"}}, "…"]}}
```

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

Without `sql`, the tool returns each table's row count, columns and first rows. No handle is created.

## 3. The rules the agent has to know

These go into the tool description. There are deliberately few:

1. **One row per item.** `row` is its zero-based position. `error` says what could not be read.
2. **Names describe nesting.** `elementId.guid` is the field `guid` inside `elementId`. A name ending in `[]` holds a list as JSON, for `json_each`. The same names in the `select` build the output. Quote them with backticks.
3. **Inputs are included.** Each row starts with the input that was sent, so a result row knows its element. If an output field has the same name, it is called `result.<name>`.
4. **Property reads need `columns`.** Give one name per property, in the order they were read.
5. **Null means no value.** When the rows are passed to a command, a row containing a null is skipped and reported. Use `left join` so unmatched rows stay visible.
6. **Property values are text.** Use `num(x)` to calculate or compare, and copy the original text, not the number. Read with `useSIUnits: true`; otherwise numbers are rounded for display.
7. **Extra functions:** `num(x)`, `median(x)`, `stddev(x)`. `lower`, `upper` and `collate nocase` also handle accented letters.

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
| Accidental cross join | Refused by the row limit |
| Mistyped column | Error; not silently read as text once the setting in 5.3 is off |

**Name clashes:** 10 of the 73 positional commands have a field in both input and output. DuplicateAttributes shows why both must stay: its input `attributeId` is the original and its output `attributeId` is the copy.

## 5. Implementation

### 5.1 Contract for property reads

Property reads have a second ordered input list. It is the only addition to the contracts.

```python
@dataclass(frozen=True)
class Columns:
    """A second input list whose order every output row's nested list follows."""

    input_field: str    # "properties"
    output_field: str   # "propertyValues"


@dataclass(frozen=True)
class Positional:
    ...
    columns: Columns | None = None
```

```python
("tapir", "GetPropertyValuesOfElements"): CommandMetadata(
    SIZE_BASED,
    positional=Positional(
        "elements", "propertyValuesForElements", ("ErrorItem",),
        columns=Columns("properties", "propertyValues"),
    ),
    reason="Rows follow elements; each row's propertyValues follows properties.",
    reviewed="…",
),
```

GetPropertyValuesOfElementComponents has the same cells and gets the same contract. GetPropertyValuesOfAttributes states the same order, but its entry is still an outcome list; review it as positional before adding `columns`. `metadata_check` verifies that both fields exist and are lists.

`Axis` and `Batch` each gain `columns: tuple = ()`, the submitted properties taken from the validated arguments. The stored data stays Tapir's own response. No grid object is stored.

One function reads a cell, for both the table and the summary:

```python
UNDEFINED = "<Undefined>"


def read_cell(cell: Mapping) -> tuple[str | None, str | None]:
    """A property cell's value, or why it has none."""
    if "error" in cell:
        return None, cell["error"]["message"]
    value = cell["propertyValue"]["value"]
    return (None, "undefined") if value == UNDEFINED else (value, None)
```

The read's handle summary counts cells next to rows. Its error groups name the column index, because Archicad's own messages do not say which property failed.

### 5.2 Tables (`results/tables.py`)

```python
def flatten(item: Any, prefix: str = "") -> dict[str, Any]:
    """Nested fields become dotted names; lists become JSON text in a column ending in []."""
    if isinstance(item, Mapping):
        parts = (flatten(value, f"{prefix}.{key}" if prefix else key).items() for key, value in item.items())
        return dict(chain.from_iterable(parts))
    if is_sequence(item):
        return {f"{prefix or 'value'}[]": json.dumps(item, ensure_ascii=False)}
    return {prefix or "value": item}


def unflatten(record: dict[str, Any]) -> Any:
    """The reverse of flatten. A single column named value gives a plain value."""
    if list(record) == ["value"]:
        return record["value"]
    result: dict[str, Any] = {}
    for name, value in record.items():
        *parents, leaf = name.split(".")
        node = result
        for parent in parents:
            node = node.setdefault(parent, {})
        if leaf.endswith("[]"):
            leaf, value = leaf[:-2], None if value is None else json.loads(value)
        node[leaf] = value
    return result
```

`unflatten` must turn bad list JSON, and names that use a field both as a value and as a parent (`a` and `a.b`), into a ToolError.

```python
def outcome_record(sent: Any, slot: BatchSlot, item: Any) -> dict:
    """One table row: the input that was sent, then the fields of its result."""
    if item is sent:
        return flatten(item)  # a query row is its own input
    record = flatten(sent) if sent is not None else {}
    if not slot.is_success:
        return record | {"error": slot.error.message if slot.is_error else "not sent"}
    for name, value in flatten(item).items():
        record[f"result.{name}" if name in record else name] = value
    return record


def property_record(sent: Any, slot: BatchSlot, item: Any, names: list[str], columns: Columns) -> dict:
    """One table row: the input that was sent, then one named column per property."""
    record = (flatten(sent) if sent is not None else {}) | dict.fromkeys(names)
    if not slot.is_success:
        return record | {"error": slot.error.message if slot.is_error else "not sent"}
    problems = []
    for name, cell in zip(names, item[columns.output_field], strict=True):
        record[name], problem = read_cell(cell)
        if problem:
            problems.append(f"{name}: {problem}")
    return record | {"error": "; ".join(problems) or None}
```

Choosing the list:

- `path` may be omitted when the result has exactly one outcome list. Otherwise the error names the available lists.
- An outcome list gives rows with inputs and errors. Any other list is flattened as it is, and an object becomes one row.
- `columns` is required for a property read and rejected elsewhere. A wrong count names the properties that were read.
- A position that was never sent keeps the input its source knows, so its `elementId.guid` is filled in and its `error` is `not sent`. The reference code already does this. Only a source without known inputs, such as a failed creation, leaves the columns null.

### 5.3 Engine (`results/query.py`)

Every query gets its own in-memory database, which is dropped afterwards. The tables are created first; only then is the connection locked.

```python
FUNCTIONS = {"num": _number, "lower": _text(str.lower), "upper": _text(str.upper)}
AGGREGATES = {"median": Median, "stddev": Stddev}
ALLOWED = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}


def lock(db: sqlite3.Connection, seconds: float) -> None:
    for name, function in FUNCTIONS.items():
        db.create_function(name, 1, function, deterministic=True)
    for name, aggregate in AGGREGATES.items():
        db.create_aggregate(name, 1, aggregate)
    db.create_collation("NOCASE", _collate)
    # Without this, a mistyped column in double quotes is silently read as text.
    db.setconfig(sqlite3.SQLITE_DBCONFIG_DQS_DML, False)
    db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, MAX_VALUE_BYTES)
    deadline = time.monotonic() + seconds
    db.set_progress_handler(lambda: time.monotonic() > deadline, 10_000)
    # Last: from here on, only reading is possible.
    db.set_authorizer(lambda action, *_: sqlite3.SQLITE_OK if action in ALLOWED else sqlite3.SQLITE_DENY)
```

- `num` returns null for anything that is not a finite number. SQLite's own `cast` would turn `SW-1` into 0.
- `_collate` sorts by base letter first, so `Épület` comes before `Zóna`. `É` and `é` are equal, `E` and `É` are not.
- Starting limits: 5 seconds, 200,000 output rows, 10 MB per value. They are constants until someone needs to change them.
- **No `regexp`.** Python's regular expressions can hang on some patterns, and neither the time limit nor another thread can stop them. `like` and `glob` are available.

### 5.4 The result

```python
items = [unflatten(dict(zip(names, row))) for row in rows]
slots = tuple(
    BatchSlot.upstream_failed() if None in row else BatchSlot.success(item)
    for row, item in zip(rows, items)
)
return StoredResult({"rows": items}, summary, {"rows": Batch(BatchResult(slots), tuple(items))})
```

The rows are also stored as their own inputs, so a row that is not sent can still be identified in the write result. This is the whole connection to the batch logic. A reference to `rows` already forwards successful slots only and projects the outcomes back. Duplicate column names in the `select` are an error.

### 5.5 Tool (`tools/custom/result_tools.py`)

- `result_transform(tables, sql=None)` runs through the job store, so its result gets a handle with the usual lifetime. `Job.port` becomes optional, because a query has no Archicad instance.
- It always returns a handle and the preview, through the existing `Completion` with the delivery reason `query`.
- Annotations: read-only, not destructive, no outside world.

### 5.6 Simplify command references

Done. A reference has only `$handle` and `path` and inserts items unchanged. `result_read` takes one path. Two things now need a query, so the tool description and the refused call should point to `result_transform`:

- The elements that were written successfully: ``select `elementId.guid` from written where error is null``.
- Details used as elements: ``select `elementId.guid` from details``.

## 6. Order of work

1. **Property contract:** `Columns`, the property read metadata entries, the metadata check, cell counts in the summary.
2. **Tables:** `flatten`, `unflatten`, both record builders, choosing the list.
3. **Engine:** functions, lock, limits, error messages.
4. **Tool:** `result_transform`, the call without `sql`, optional job port, description, manifest entry.
5. **References:** mention `result_transform` in the descriptions and in the error of a refused reference.
6. **Docs and an end-to-end test** with a mocked Archicad, then one agreed live copy on the test project.

Each step leaves the test suite passing and can be committed on its own.

## 7. Tests

1. `flatten` and `unflatten` round-trip nested objects, lists, plain values and booleans; bad names and bad list JSON are clear errors.
2. Property table: a failed row, an undefined cell, an unavailable cell and a row that was never sent.
3. Wrong or missing `columns`: the error names the properties that were read.
4. A field in both input and output: DuplicateAttributes keeps both.
5. Lookup copy: only complete rows are sent, and the write reports the others at their positions.
6. Pairing by position with lists of different lengths.
7. A result with no complete row: nothing is sent. Rows that were not sent still show their element in the write result.
8. A query result used as a table in another query.
9. Refused: attaching, changing data, creating tables, `pragma`, extensions, two statements.
10. Stopped: endless query, too many rows, too large value. The next query still works.
11. Error messages: a mistyped column lists the columns, an unknown function lists the extra ones.
12. Every registered function appears in the tool description.
13. `num`, `median`, `stddev`, accented `lower`/`upper` and sorting.
14. Literal write calls are unchanged.

## 8. Limits we accept

- **No geometry.** Archicad finds spatial relations (GetRelationsOfElements, GetConnectedElements, GetCollisions, bounding boxes); SQL joins the pairs.
- **No fuzzy matching.** The agent decides and passes a small mapping table with `values`.
- **No steps between Archicad calls,** and no columns that depend on the data.
- **Joining on a key that is not unique multiplies rows,** so one element could be written twice. The row counts show it.
- **Optional fields cannot be left empty per row.** A null skips the row, so rows with different fields need separate queries.
- **SQLite returns true and false as 1 and 0.** The command's own validation turns them back where it expects a boolean.

## 9. Open questions

1. **Duplicate targets.** Should a property write reject two rows for the same element and property? I suggest waiting until it causes a real problem.
2. **Typed reads.** GetTypedPropertyValuesOfElements would give real numbers without `num`, but it needs its own cell reader and its values cannot be written back directly. I suggest adding it after the first version works.
3. **DuckDB** has regular expressions, lists and booleans built in, at the cost of a dependency. The tool's interface would stay the same, so this can wait for evidence that agents need it.
