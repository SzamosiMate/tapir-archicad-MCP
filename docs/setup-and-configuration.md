# Setup and configuration

See [Command discovery](command-discovery.md) for searching the Archicad catalogue and continuing a search across calls.

This guide covers installation, troubleshooting, server options, and advanced usage. For a quick introduction, see the [README](../README.md).

## Requirements

- Archicad running on Windows or macOS, with a project open.
- The [Tapir Archicad Add-On](https://github.com/ENZYME-APD/tapir-archicad-automation), which provides Archicad automation commands. Install it for your Archicad version; discovery marks instances without Tapir as unavailable.
- [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs and runs the MCP server and its dependencies. It must be available on the PATH seen by your MCP client.
- An MCP client: the AI application that connects to the server.

uv can download a compatible Python version if needed. If managing Python yourself, the server supports Python 3.12, 3.13, and 3.14.

The server connects to running Archicad instances on its host and targets Tapir 3.1.0. Available commands and parameters depend on the installed Archicad and Tapir versions. Discovery reports version warnings.

## Installation

Choose one installation method for your client. After setup, restart the client if needed and use the [verification prompt](#verify-the-connection).

### MCP bundle

If your client supports [MCP bundles](https://github.com/modelcontextprotocol/mcpb), download [tapir-archicad.mcpb](https://github.com/SzamosiMate/tapir-archicad-MCP/releases/latest/download/tapir-archicad.mcpb) and open it in the client. The bundle uses `uv` to provision Python and its locked dependencies. The first launch may take a while while the environment is prepared.

### Manual configuration

For clients that support the standard `mcpServers` configuration, add the following entry to the client's configuration file. Preserve any existing servers:

```json
{
  "mcpServers": {
    "ArchicadTapir": {
      "command": "uvx",
      "args": ["--from", "tapir-archicad-mcp", "archicad-server"]
    }
  }
}
```

For Claude Desktop, the configuration file is normally:

- Windows: `%APPDATA%\Claude\claude_desktop_config.json`
- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`

The Microsoft Store build of Claude Desktop does not read the usual `%APPDATA%` configuration file; the bundle is an alternative. Other clients may use a different file or configuration format; follow your client's MCP setup instructions and use the same command and arguments.

### Verify the connection

Open Archicad and ask your assistant:

> What Archicad projects do I have open?

The `discovery_list_active_archicads` tool reports ready instances with project names and ports, and reports unavailable instances separately. If more than one instance is open, use its port to target the one you want.

## Troubleshooting

- **The client cannot find `uv` or `uvx`:** Install [uv](https://docs.astral.sh/uv/getting-started/installation/), restart the client, and check that its environment can find the executable. GUI applications may use a different PATH than your terminal; if needed, use the executable's absolute path in the client configuration.
- **The bundle fails to install or the server disconnects:** Uninstall the bundle, restart the client, and reinstall it. The first launch can take longer while uv prepares the environment.
- **No ready Archicad instance appears:** Check that Archicad is running and the Tapir add-on is installed and loaded. Discovery reports missing Tapir or unresponsive instances separately; it also reports version warnings.
- **A command is slow or its response is lost:** See [long-running commands](#long-running-commands) before repeating an operation that changes a project.
- **Server logs:** Look in `~/.tapir_mcp/logs` (on Windows, under your user profile). Every running server writes its own file, with its start time and process ID in the name. Files that were not used for 14 days are deleted.
- **Claude Desktop logs:** On Windows, check `%APPDATA%\Claude\logs\mcp-server-Archicad (Tapir).log`. For the Microsoft Store build, check `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\logs\mcp-server-Archicad (Tapir).log`.

## Server options

Pass flags to `archicad-server` after its name, or set the corresponding environment variables in the server process. CLI flags override environment variables.

| Flag | Environment variable | Default | Description |
| --- | --- | --- | --- |
| `--transport` | — | `stdio` | `stdio`, `sse`, or `streamable-http` |
| `--host` | `TAPIR_MCP_HOST` | `127.0.0.1` | HTTP bind address |
| `--port` | `TAPIR_MCP_PORT` | `8000` | HTTP bind port |
| `--streamable-http-path` | `TAPIR_MCP_STREAMABLE_HTTP_PATH` | `/mcp` | Streamable HTTP endpoint path |
| `--mount-path` | `TAPIR_MCP_MOUNT_PATH` | None | Optional SSE route prefix |
| `--token` | `TAPIR_MCP_TOKEN` | None | Optional bearer token for HTTP; ignored for stdio |
| `--async-threshold-seconds` | `TAPIR_MCP_ASYNC_THRESHOLD_SECONDS` | `45` | Maximum wait before returning a running job handle |
| `--job-ttl-seconds` | `TAPIR_MCP_JOB_TTL_SECONDS` | `86400` | Lifetime of finished jobs and their results. Set to `0` to disable age expiry. |
| `--max-completed-jobs` | `TAPIR_MCP_MAX_COMPLETED_JOBS` | `128` | Maximum retained finished jobs |
| `--result-store-max-bytes` | `TAPIR_MCP_RESULT_STORE_MAX_BYTES` | `4294967296` | Disk space for all retained results, in the temporary folder. At least 64 MiB. |
| `--query-max-seconds` | `TAPIR_MCP_QUERY_MAX_SECONDS` | `60` | Longest time an SQL query may run |
| `--read-part-items` | `TAPIR_MCP_READ_PART_ITEMS` | `5000` | A read of more items than this is sent to Archicad in parts of this size |
| `--result-auto-max-bytes` | `TAPIR_MCP_RESULT_AUTO_MAX_BYTES` | `32768` | UTF-8 JSON limit for automatic inline delivery and result reads |
| `--result-inline-max-bytes` | `TAPIR_MCP_RESULT_INLINE_MAX_BYTES` | `131072` | UTF-8 JSON limit for explicit inline delivery |

## HTTP transports

For example, start a local Streamable HTTP server:

```sh
uvx --from tapir-archicad-mcp archicad-server --transport streamable-http
```

Connect an HTTP-capable MCP client to `http://127.0.0.1:8000/mcp`. Use `--streamable-http-path` to change the endpoint or `--transport sse` for SSE. For HTTP transports, set `TAPIR_MCP_TOKEN` in the server environment (or pass `--token`) to require a bearer token; configure the client to send that token as an Authorization header. Authentication is optional and is not enabled by default. The default bind address accepts local connections only. Consider transport encryption and network access controls before exposing an HTTP server beyond your machine.

The HTTP server's port is separate from the port identifying an Archicad instance.

## Working with results

### Native menu actions

With Tapir 3.0.0 or later, ask your assistant to search a specific project's menus for an action such as “Label Selected Elements”. Use the same Archicad instance port for search and execution. A fresh search without a port covers only the 855 offline commands.

Search omits actions that Tapir flags as opening a dialog. Disabled items can still appear because changing the selection may enable them. See [Native menu actions](command-discovery.md#native-menu-actions) for examples and how to set a switch to a specific state.

### Element queries

With Tapir 2.0.0 or newer, ask your assistant to find elements by type, property values, or classification. For example, ask it to find exterior walls with a fire rating of at least 60 minutes using the properties available in your project. The `elements_query` command accepts nested AND/OR conditions and returns a reusable handle to the matching element IDs in automatic mode.

By default, the command searches the floor plan. Pass `params.elements` to filter a list of candidate IDs while preserving their order and duplicate matches. An empty candidate list yields no matches.

When calling the command directly, look up its schema with `archicad_get_command_schema` and set `params.query.schema_version` to `"1.0"`. Use `properties_search_properties` to find property GUIDs. Set `includeEnumValues` to `true` to look up enumeration choices and pass their exact case-sensitive labels in the query.

### Long-running commands

Commands normally return their result directly. If a command takes longer than 45 seconds by default, `archicad_call_tool` returns a job handle while execution continues:

```json
{"status": "running", "jobHandle": "job:83af21..."}
```

Call `archicad_get_job(job_handle="job:83af21...")` to check it; repeat while the status is `running`. The final status is `completed` or `failed`. If your client times out sooner, lower `--async-threshold-seconds`.

A read of more than 5,000 items is sent to Archicad in parts, and its answer is one result as usual. While it runs, `progress` shows how many items are done. All parts are sent at once, so that nothing can change the project between them. This also means that the read cannot be stopped, and that Archicad does nothing else until it ends: other commands, and listing the open Archicads, wait. If a part fails, only its items are failed. Read them again with a query for the rows that have an `error`.

If a response is lost, call `archicad_get_job()` to list recent jobs before repeating a command that changes the project. Cancelling a request does not stop a command already started, and retrying it may duplicate changes. Jobs remain available across HTTP client reconnects while the server is running, but are lost on restart. Finished jobs expire after 24 hours by default, with at most 128 retained. If their results need more disk space than allowed, the oldest are removed earlier. The temporary files are deleted when the server stops.

### Reusing and reading results

Set `resultMode` alongside the `name` and `arguments` of `archicad_call_tool`. `auto` returns small informative results inline and delivers large results, bare ID lists, and many acknowledgement batches by handle. `inline` requests inline data up to the configured inline limit. If it is exceeded, the response includes a result handle and the reason. `handle` always returns a result handle on successful completion. A slow command first returns a job handle in any mode. Poll with `archicad_get_job` to receive the originally requested delivery mode.

A fast inline response contains the command data directly. A completed inline poll puts the same data in its `result` field. Handle delivery includes `resultHandle` and a summary. `summary.tables` lists every returned list with its number of rows and its columns, and `notices` shows everything else, such as a status, a count or warnings. If Archicad returns a different number of results than items were sent, the answer always comes as a handle with a `warning`, because the results may not line up.

Limits are UTF-8 bytes of compact JSON; at about four bytes per token, the defaults are roughly 8,000 and 32,000 tokens. CLI flags override environment values. Limits must be positive, and the automatic limit must be at most the explicit inline limit.

To pass stored element IDs from `elements_get_selected_elements` or `elements_query` into `elements_get_details_of_elements`, use this execution request with your result handle and port.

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

A reference can replace any value inside `params`, at any depth. The server substitutes the selected stored data before validation, so that data must have the shape the command expects at that spot. A command whose Archicad name starts with `Get` leaves out fields it does not take and lists them under `summary.ignoredColumns`. All other commands refuse them. If anything else is wrong with the data, such as a missing field, the call is refused. Paths use field names and zero-based indices. Omit a path to select the root. Stored results keep Tapir's own item shapes. Selecting a batch field as a command argument passes its successful items. A call that uses a reference always returns a result handle, whose summary counts successful, failed and skipped positions. Chaining into another aligned command preserves positions: an item that was never sent, because it failed earlier, reads as `{"skipped": "upstream_failed"}` in `result_read`, and a reference to it is rejected.

Incomplete items of any other list are left out and counted under `summary.notSent`. If a command matches two lists by position, such as elements and their highlight colors, incomplete items would shift the pairs, so the call is refused.

`archicad_get_command_schema` lists the columns of every returned list under `returns`, which is usually enough to plan a query. Request `include_output: true` to see the full schema of the command data; schemas over 20 KB are replaced by a short note.

To inspect a snapshot, call `result_read` with `resultHandle` and a `path`, for example `["detailsOfElements"]` for the list or `["detailsOfElements", 12]` for one item. Repeat the same path with the returned `continuation` while `truncated` is true. Each entry identifies its original path. A large object can span several entries at child paths, and a long string can span entries with character offsets.

Handle summaries group errors by Archicad code. Counts distinguish failed items from failures inherited from an earlier command. An item that was only partly done, such as a layout created without its drawing, counts as successful and its error is listed with the state `partial`. An empty answer to a write counts as failed: Tapir gives one, for example, to the second of two values for the same property. If there are more groups than fit in the summary, use the omitted counts and list the errors with `result_transform`, for example ``select `elementId.guid`, error from written where error is not null``.

### Transform results with SQL

`result_transform` runs one read-only SQLite `select` over retained results and stores the answer as a new result handle. It does not contact Archicad. This copies the fire rating of each zone to the walls with the same apartment number:

```json
{
  "tables": {
    "walls": {"$handle": "result:example1", "entryNames": ["apartment"]},
    "zones": {"$handle": "result:example2", "entryNames": ["apartment", "fire"]}
  },
  "sql": "select w.`elementId.guid`, '<property GUID>' as `propertyId.guid`, z.fire as `propertyValue.value` from walls w left join zones z on z.apartment = w.apartment"
}
```

Pass the new handle to `properties_set_property_values_of_elements` with `{"$handle": "result:…", "path": ["rows"]}`.

- Every item of the list is a table row. It starts with the input that was sent, followed by the fields of its result. A result field with the name of a sent one is called `result.<name>`. `row` is its position and `error` says what failed.
- Column names describe nesting: `elementId.guid` is `guid` inside `elementId`. A name ending in `[]` holds a list as JSON or null, and anything else there is refused. The names in the `select` build the output items the same way.
- `entryNames` is optional. It names the entries of the list inside each item, so each entry gets a column of its own. For a property read, give one name per property, in the order they were read. The column holds the value; other fields get columns such as `name.propertyValue.status`.
- `properties_get_property_values_of_elements` returns rounded display text. To calculate, use `properties_get_typed_property_values_of_elements`, which returns exact numbers. Alternatively read with `useSIUnits: true` and convert with `num(x)`.
- A row containing a null is not sent when the rows are passed to a command. It is counted as `upstream_failed` at its position.
- The response lists the new table under `summary.tables`, like any other handle, and the number of rows it read under `summary.sources`.
- `median`, `stddev`, `num` and accent-aware `lower`, `upper` and `collate nocase` are added to SQLite's own functions.
- Text patterns: `x regexp pattern`, `regexp_extract(x, pattern)` and `regexp_replace(x, pattern, new)`. A pattern that takes more than a second on one text is stopped.
- Shapes: `outline(points, arcs, holes)` makes a shape from the lists of an element. `st_area`, `st_contains`, `st_distance`, `st_intersection`, `st_difference` and `st_union` work with shapes and keep arcs. The [guide](Guide%20-%20working%20with%20results%20and%20SQL.md) has examples.
- A query is stopped after 60 seconds by default, or when its tables or its answer need more space than all results may take. A single value can have up to 10 MB. There is no limit on rows.

### Save and load tables

`result_save` writes a table of a retained result to a file, and `result_transform` can use a file as a table. This saves the walls, and later joins the edited file with them:

```json
{"table": {"$handle": "result:example1"}, "to": {"file": "C:/Projects/walls.xlsx", "table": "Walls"}}
```

```json
{
  "tables": {
    "edited": {"file": "C:/Projects/walls.xlsx", "table": "Walls"},
    "walls": {"$handle": "result:example1"}
  },
  "sql": "select w.`elementId.guid`, e.fire from walls w join edited e on e.`elementId.guid` = w.`elementId.guid`"
}
```

- `.xlsx` is for people. A formula has a value only after the file was saved in Excel. An error such as `#N/A` counts as an empty cell.
- `.db` (SQLite) is for large or lasting data. It can hold several tables, and is queried without loading it.
- `.csv` is for other programs. All its values are read as text, so use `num(x)` to calculate.
- The first row of a sheet or CSV file holds the column names. An empty cell is null. An empty row between others keeps its position; empty rows at the end are left out.
- Join an edited file by GUID, as above. Row numbers no longer match once somebody has sorted, added or deleted rows.
- An existing file, or table of a `.db` file, is only replaced with `"overwrite": true`.
- Files need the default `stdio` transport. Over HTTP they are refused, because they would be on the server's computer.

### Results of earlier commands

Small results that were returned directly can be used too: `archicad_get_job()` lists the `resultHandle` of every completed command.

Clients migrating from `page_token` and `next_page_token` can request `resultMode: "handle"` once and read the retained result through `result_read`. Both handles expire together, and retained results can be read after the original Archicad instance closes.
