# Setup and configuration

This guide covers installation, troubleshooting, server options, and HTTP transports. For a quick introduction, see the [README](../README.md).

See [Command discovery](command-discovery.md) for searching the Archicad catalogue and continuing a search across calls, and [Results and SQL](results-and-sql.md) for reusing, transforming, and saving results.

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
      "args": ["--from", "tapir-archicad-mcp@latest", "archicad-server"]
    }
  }
}
```

`@latest` checks for a new version at every start. Without it, `uvx` keeps using the version it downloaded first. To stay on one version, give its number instead, such as `tapir-archicad-mcp@1.0.0`.

For Claude Desktop, the configuration file is normally:

- Windows: `%APPDATA%\Claude\claude_desktop_config.json`
- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`

The Microsoft Store build of Claude Desktop does not read the usual `%APPDATA%` configuration file; the bundle is an alternative. Other clients may use a different file or configuration format; follow your client's MCP setup instructions and use the same command and arguments.

### Claude Code

Add the server to Claude Code itself, also if you use Claude Code in the desktop app and the server is already in `claude_desktop_config.json`. Claude Code [does not follow slow commands as tasks](https://code.claude.com/docs/en/mcp#mcp-tasks-in-vs-code-and-the-desktop-app) for servers from that file, so the assistant has to poll them.

```sh
claude mcp add --scope user ArchicadTapir -- uvx --from tapir-archicad-mcp@latest archicad-server
```

This makes the server available in all your projects. If the `claude` command is not available, for example because you only use the desktop app, add the `mcpServers` entry from above to `.claude.json` in your user folder, and keep everything else in that file. Then start a new session.

### Verify the connection

Open Archicad and ask your assistant:

> What Archicad projects do I have open?

The `discovery_list_active_archicads` tool reports ready instances with project names and ports, and reports unavailable instances separately. If more than one instance is open, use its port to target the one you want.

## Troubleshooting

- **The client cannot find `uv` or `uvx`:** Install [uv](https://docs.astral.sh/uv/getting-started/installation/), restart the client, and check that its environment can find the executable. GUI applications may use a different PATH than your terminal; if needed, use the executable's absolute path in the client configuration.
- **The bundle fails to install or the server disconnects:** Uninstall the bundle, restart the client, and reinstall it. The first launch can take longer while uv prepares the environment.
- **The server does not start without internet access:** `@latest` has to reach [PyPI](https://pypi.org), the Python package index, at every start. Remove `@latest` from the command to start the downloaded version instead.
- **No ready Archicad instance appears:** Check that Archicad is running and the Tapir add-on is installed and loaded. Discovery reports missing Tapir or unresponsive instances separately; it also reports version warnings.
- **A command is slow or its response is lost:** See [long-running commands](results-and-sql.md#long-running-commands) before repeating an operation that changes a project.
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
| `--task-threshold-seconds` | `TAPIR_MCP_TASK_THRESHOLD_SECONDS` | `10` | Maximum wait before returning a task, for clients that support [MCP tasks](results-and-sql.md#long-running-commands) |
| `--job-ttl-seconds` | `TAPIR_MCP_JOB_TTL_SECONDS` | `86400` | Lifetime of finished jobs and their results. Set to `0` to disable age expiry. |
| `--max-completed-jobs` | `TAPIR_MCP_MAX_COMPLETED_JOBS` | `128` | Maximum retained finished jobs |
| `--result-store-max-bytes` | `TAPIR_MCP_RESULT_STORE_MAX_BYTES` | `4294967296` | Disk space for all retained results, in the temporary folder. At least 64 MiB. |
| `--query-max-seconds` | `TAPIR_MCP_QUERY_MAX_SECONDS` | `60` | Longest time an SQL query may run |
| `--read-part-items` | `TAPIR_MCP_READ_PART_ITEMS` | `5000` | A read of more items than this is sent to Archicad in parts of this size |
| `--result-auto-max-bytes` | `TAPIR_MCP_RESULT_AUTO_MAX_BYTES` | `32768` | UTF-8 JSON limit for automatic inline delivery and result reads |
| `--result-inline-max-bytes` | `TAPIR_MCP_RESULT_INLINE_MAX_BYTES` | `131072` | UTF-8 JSON limit for explicit inline delivery |

Limits must be positive, except for `--job-ttl-seconds`, and the automatic limit must be at most the explicit inline limit. See [Results and SQL](results-and-sql.md#how-results-are-delivered) for what the result limits do.

## HTTP transports

For example, start a local Streamable HTTP server:

```sh
uvx --from tapir-archicad-mcp@latest archicad-server --transport streamable-http
```

Connect an HTTP-capable MCP client to `http://127.0.0.1:8000/mcp`. Use `--streamable-http-path` to change the endpoint or `--transport sse` for SSE. For HTTP transports, set `TAPIR_MCP_TOKEN` in the server environment (or pass `--token`) to require a bearer token; configure the client to send that token as an Authorization header. Authentication is optional and is not enabled by default. The default bind address accepts local connections only. Consider transport encryption and network access controls before exposing an HTTP server beyond your machine.

The HTTP server's port is separate from the port identifying an Archicad instance.

## Finding actions and elements

### Native menu actions

With Tapir 3.0.0 or later, ask your assistant to search a specific project's menus for an action such as “Label Selected Elements”. Use the same Archicad instance port for search and execution. A fresh search without a port covers only the 855 offline commands.

Search omits actions that Tapir flags as opening a dialog. Disabled items can still appear because changing the selection may enable them. See [Native menu actions](command-discovery.md#native-menu-actions) for examples and how to set a switch to a specific state.

### Element queries

With Tapir 2.0.0 or newer, ask your assistant to find elements by type, property values, or classification. For example, ask it to find exterior walls with a fire rating of at least 60 minutes using the properties available in your project. The `elements_query` command accepts nested AND/OR conditions and returns a [result handle](results-and-sql.md#use-a-result-in-a-command) to the matching element IDs, ready for the next command.

By default, the command searches the floor plan. Pass `params.elements` to filter a list of candidate IDs while preserving their order and duplicate matches. An empty candidate list yields no matches.

When calling the command directly, look up its schema with `archicad_get_command_schema` and set `params.query.schema_version` to `"1.0"`. Use `properties_search_properties` to find property GUIDs. Set `includeEnumValues` to `true` to look up enumeration choices and pass their exact case-sensitive labels in the query.
