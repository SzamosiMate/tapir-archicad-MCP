# Results and SQL

The server keeps the result of every command for a while. A later command can use it, `result_transform` can query it with SQL, and `result_save` can write it to a file. The data stays on the server, so the assistant does not have to copy long lists of element IDs.

See [SQL examples](sql-examples.md) for complete workflows, and [Setup and configuration](setup-and-configuration.md#server-options) for the settings mentioned here.

```text
READ                     TRANSFORM                   WRITE
Archicad command    →    result_transform      →     Archicad command
returns a handle         SQL over handles,           takes the handle
                         returns a new handle        in place of a list
```

## How results are delivered

Set `resultMode` next to the `name` and `arguments` of `archicad_call_tool`:

| Mode | Delivery |
| --- | --- |
| `auto` (default) | Small informative results directly. Large results, bare ID lists, and most write confirmations as a handle. |
| `inline` | Directly, up to the inline limit. Above it, a handle with the reason. |
| `handle` | Always a handle. |

A handle response contains the `resultHandle` and a `summary`:

- `summary.tables` lists every returned list with its number of rows and its columns.
- `notices` shows everything else in the result, such as a status, a count, or warnings.
- Errors are grouped by their Archicad code. Counts distinguish items that failed from items that were not sent because an earlier command failed.
- An item that was only partly done, such as a layout created without its drawing, counts as successful. Its error is listed with the state `partial`.
- An empty answer to a write counts as failed. Tapir gives one, for example, to the second of two values for the same property.

If Archicad returns a different number of results than items were sent, the answer always comes as a handle with a `warning`, because the results may not line up.

The limits are UTF-8 bytes of compact JSON. At about four bytes per token, the defaults are roughly 8,000 tokens for `auto` and 32,000 for `inline`.

`archicad_get_command_schema` lists the columns of every returned list under `returns`, which is usually enough to plan a query. Set `include_output: true` for the full schema of the returned data. Schemas over 20 KB are replaced by a short note.

## Long-running commands

A slow command continues in the background. How its result arrives depends on the client.

**Clients that support [MCP tasks](https://modelcontextprotocol.io/extensions/tasks/overview)** get a task after 10 seconds. The client follows it by itself and shows its progress, and the assistant gets the result when the command ends. In Claude Code, this needs [its own server entry](setup-and-configuration.md#claude-code). Stopping a task does not stop the command, because Archicad cannot take it back.

**Other clients** get a job handle after 45 seconds:

```json
{"status": "running", "jobHandle": "job:83af21..."}
```

Call `archicad_get_job(job_handle="job:83af21...")` to check it, and repeat while the status is `running`. The final status is `completed` or `failed`. The result is then delivered in the mode that was requested. If your client times out sooner, lower `--async-threshold-seconds`.

If a response is lost, call `archicad_get_job()` to list recent jobs before repeating a command that changes the project. Cancelling a request does not stop a command that already started, and retrying it may duplicate changes.

### Large reads

Most reads of more than 5,000 items are sent to Archicad in parts, and the answer is one result as usual. While such a read runs, the task or the `progress` of the job shows how many items are done. Reads that do not answer in the order of their input are sent in one piece.

All parts are sent at once, and Archicad works through them without a break. So the read cannot be stopped, and other commands, listing the open projects, and work in Archicad itself wait until it ends. Only another program can still change the project between two parts, if its command arrives while the parts are being sent.

If a part fails, only its items are failed. Read them again with a query for the rows that have an `error`. If all parts fail, the command fails.

### How long results are kept

Finished jobs and their results expire after 24 hours by default, with at most 128 retained. If their results need more disk space than allowed, the oldest are removed earlier. They survive a reconnecting HTTP client and a closed Archicad, but not a restart of the server. The temporary files are deleted when the server stops. To keep data longer, [save it to a file](#save-and-load-tables).

## Use a result in a command

A reference can replace any value inside `params`, at any depth. This reads the details of elements that an earlier command returned:

```json
{
  "name": "elements_get_details_of_elements",
  "resultMode": "handle",
  "arguments": {
    "port": 19723,
    "params": {"elements": {"$handle": "result:example", "path": ["elements"]}}
  }
}
```

`path` holds field names and zero-based indices. Omit it to select the whole result. The server inserts the stored data before validation, so it must have the shape the command expects at that spot.

Failed items are left out, and every answer returns to the position of its item:

![Five stored items, of which C failed. The other four are sent, and their answers return to positions 1, 2, 4 and 5 of the result. Position 3 is marked as not sent.](images/result-positions.svg)

- **Failed items are not sent.** A reference to a list passes its successful items. The result still has a position for every item, and its summary counts the successful, failed, and skipped ones.
- **Results stay aligned.** An item that was never sent reads as `{"skipped": "upstream_failed"}` in `result_read`. A reference to such an item is refused, and so is one to a null.
- **Extra fields.** A command that only reads leaves out fields it does not take and lists them under `summary.ignoredColumns`. Commands that change something refuse them, because a misspelled field could change what they do.
- **Other lists.** Some commands do not answer in the order of their input, and some take a second list. Incomplete items of these lists are left out and counted under `summary.notSent`. If a command matches two lists by position, such as elements and their highlight colors, incomplete items would shift the pairs, so the call is refused.

A call that uses a reference always returns a result handle. A handle is a snapshot: after the project changes, read again.

A small result that was returned directly can be used too. `archicad_get_job()` lists the `resultHandle` of every completed command.

## Read a result

`result_read` shows stored data as it is, without contacting Archicad. Give it a `resultHandle` and a `path`, for example `["detailsOfElements"]` for a list or `["detailsOfElements", 12]` for one item. While `truncated` is true, repeat the call with the same path and the returned `continuation`.

Each entry names its own path. A large object can span several entries, and a long string can span entries with character offsets.

To filter, count, or list errors, use a query instead.

## Transform results with SQL

`result_transform` runs one read-only SQLite `select` over retained results and stores the answer as a new result. It does not contact Archicad. This copies the fire rating of each zone to the walls with the same apartment:

```json
{
  "tables": {
    "walls": {"$handle": "result:example1", "entryNames": ["apartment"]},
    "zones": {"$handle": "result:example2", "entryNames": ["apartment", "fire"]}
  },
  "sql": "select w.`elementId.guid`, '<property GUID>' as `propertyId.guid`, z.fire as `propertyValue.value` from walls w left join zones z on z.apartment = w.apartment"
}
```

The response has a new handle, the number of rows, and the first rows. Pass it to `properties_set_property_values_of_elements` with `{"$handle": "result:…", "path": ["rows"]}`.

### Tables

`tables` gives each retained list a name. If a result has several lists, add the `path` of the one you need. Every item is a row. A read of two properties for three walls looks like this:

| row | elementId.guid | apartment | fire | error |
| --- | --- | --- | --- | --- |
| 0 | 57b8… | A1 | REI 90 | *null* |
| 1 | e806… | A2 | *null* | fire: no value |
| 2 | 3e9b… | *null* | *null* | Element not found |

- `row` is the position in the list, starting at 0. `error` says what failed.
- A row starts with the input that was sent, followed by the fields of its result, so every result knows its element. A result field with the name of a sent one is called `result.<name>`. If a command was given a filter instead of a list, nothing was sent, and the fields keep their names.
- Column names describe nesting. `elementId.guid` is `guid` inside `elementId`. A name ending in `[]` holds a list as JSON. Quote these names with backticks.
- `entryNames` gives the entries of a list inside each item a column of their own. For a property read, give one name per property, in the order they were read. The column holds the value. Other fields get columns such as `fire.propertyValue.status`.

### Build items for a command

The column names of the `select` build the output items in the same way. For example,

```sql
select `elementId.guid`, '<property GUID>' as `propertyId.guid`, 'REI 90' as `propertyValue.value` from walls
```

gives items of the shape that the property write expects:

```json
{"elementId": {"guid": "57b8…"}, "propertyId": {"guid": "<property GUID>"}, "propertyValue": {"value": "REI 90"}}
```

A row with a null, also one inside a list, is incomplete. It is not sent, but keeps its position and is counted as `upstream_failed`. This makes a difference between two cases:

| In the query | Meaning |
| --- | --- |
| `where` leaves the row out | The element is not wanted. |
| The value is null | The element is wanted, but there is no value. It is reported. |

Use `left join` to keep unmatched rows visible. Do not select `error` for a command, because it is null on every good row.

A join on a value that is not unique repeats rows. Before a write, check that no element appears twice.

### Calculate with property values

`properties_get_property_values_of_elements` returns text that is rounded for display.

- To calculate, read with `properties_get_typed_property_values_of_elements`, which returns exact numbers. Write a calculated value as `cast(x as text)`.
- To copy values, read with `useSIUnits: true` and write the text back unchanged.
- To calculate with a number inside a text, use `num(x)`. It returns null for anything that is not a number.

### Extra functions

These are available besides [SQLite's own functions](https://www.sqlite.org/lang_corefunc.html):

| Function | Result |
| --- | --- |
| `num(x)` | The number in a text, or null |
| `median(x)`, `stddev(x)` | Median and standard deviation of a group |
| `lower`, `upper`, `collate nocase` | As in SQLite, but also for accented letters |
| `x regexp pattern` | Whether the pattern occurs in the text |
| `regexp_extract(x, pattern)` | The first group of the pattern, or the whole match if there is none |
| `regexp_replace(x, pattern, new)` | The text with every match replaced |
| `outline(points, arcs, holes)` | A shape from the lists of an element |
| `st_area(shape)` | Area |
| `st_contains(shape, x, y)` | Whether a point is inside |
| `st_distance(shape, x, y)`, `st_distance(a, b)` | Distance |
| `st_intersection(a, b)`, `st_difference(a, b)` | The overlap, or what is left after cutting |
| `st_union(shape)` | The merged shape of a group of rows |

GUID columns ignore upper and lower case when they are compared.

### Shapes

`outline` takes the three lists that element details return. A list that the element does not have is null.

| Element | Points | Arcs | Holes |
| --- | --- | --- | --- |
| Slab, zone | `details.polygonOutline[]` | `details.polygonArcs[]` | `details.holes[]` |
| Fill | `details.coordinates[]` | `details.arcs[]` | `details.holes[]` |

A shape is a JSON list of pieces, each with `polygonOutline`, `polygonArcs`, and `holes`. Use `json_each` to get one row per piece. Lengths are in meters. No shape, such as an empty overlap, is null.

Arcs stay arcs, even when a cut goes through them, so a result can be written back as an editable slab. Shapes are flat outlines: for overlaps in 3D, use `elements_get_collisions`.

### Limits

- A query is stopped after 60 seconds by default, including the time to load its tables, or when its tables or its answer need more space than all results may take.
- A single value can have up to 10 MB. There is no limit on rows.
- A text pattern that takes more than a second on one text is stopped.

## Save and load tables

`result_save` writes a table of a retained result to a file, and `result_transform` can use a file as a table. This saves the walls:

```json
{"table": {"$handle": "result:example1"}, "to": {"file": "C:/Projects/walls.xlsx", "table": "Walls"}}
```

After the file was edited, this joins it with the walls:

```json
{
  "tables": {
    "edited": {"file": "C:/Projects/walls.xlsx", "table": "Walls"},
    "walls": {"$handle": "result:example1"}
  },
  "sql": "select w.`elementId.guid`, e.fire from walls w join edited e on e.`elementId.guid` = w.`elementId.guid`"
}
```

The file ending decides the format. `table` is the name of a sheet or of a table in a `.db` file.

| Format | For | Notes |
| --- | --- | --- |
| `.xlsx` | People | A formula has a value only after the file was saved in Excel. An error such as `#N/A` counts as an empty cell. |
| `.db` (SQLite) | Large or lasting data | Holds several tables, and is queried without loading it. |
| `.csv` | Other programs | All values are read as text, so use `num(x)` to calculate. |

- The first row of a sheet or CSV file holds the column names. An empty cell is null. An empty row between others keeps its position, and empty rows at the end are left out.
- Join an edited file by GUID, as above. Row numbers no longer match once somebody has sorted, added, or deleted rows.
- An existing file, or table of a `.db` file, is only replaced with `"overwrite": true`.
- Files need the default `stdio` transport. Over HTTP they are refused, because they would be on the server's computer.

## Migrate from page tokens

Earlier versions returned long results in pages with `next_page_token`. Commands no longer take a `page_token`. Request `resultMode: "handle"` once, and read the result with `result_read` or query it with `result_transform`.
