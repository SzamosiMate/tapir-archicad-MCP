# Archicad Tapir MCP Server

Connect your AI assistant to Archicad. Use natural language to explore projects and automate workflows through the [Tapir add-on](https://github.com/ENZYME-APD/tapir-archicad-automation) and the official Archicad JSON API.

[![PyPI version](https://img.shields.io/pypi/v/tapir-archicad-mcp)](https://pypi.org/project/tapir-archicad-mcp/)
[![CI](https://github.com/SzamosiMate/tapir-archicad-MCP/actions/workflows/test.yml/badge.svg?branch=master)](https://github.com/SzamosiMate/tapir-archicad-MCP/actions/workflows/test.yml)
![Platforms: Windows and macOS](https://img.shields.io/badge/platforms-Windows%20%7C%20macOS-blue)
[![Supported Tapir version](https://img.shields.io/badge/Tapir_Add--On-3.1.0-blue)](https://github.com/ENZYME-APD/tapir-archicad-automation/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## See it in action

Astra uses photos and a plan as references to model in Archicad.

[![Watch the Archicad modeling demo on YouTube](https://img.youtube.com/vi/LuWmoVjfpUA/hqdefault.jpg)](https://www.youtube.com/watch?v=LuWmoVjfpUA)

## What can it do?

- Inspect open projects, elements, properties, and attributes.
- Find elements that match conditions on type, properties, and classifications.
- Create and modify model elements, and work with views and layouts.
- Combine, calculate, and compare project data [with SQL](docs/results-and-sql.md), and exchange it with Excel.
- Export project data and use supported IFC and Teamwork commands.
- Search **855 Archicad commands** offline. With Tapir 3.0.0 or later, [search and run native menu actions](docs/command-discovery.md#native-menu-actions).
- Connect to multiple running Archicad instances.

## Quick start

Before installing the MCP server, make sure Archicad is running on Windows or macOS and install these two requirements:

1. **[Tapir add-on](https://github.com/ENZYME-APD/tapir-archicad-automation)** — an Archicad add-on that gives the server access to Archicad's automation commands. Install it in Archicad for the version you use.
2. **[uv](https://docs.astral.sh/uv/getting-started/installation/)** — a tool that installs and runs the MCP server and its dependencies. Install it on the computer running Archicad.

You'll also need an MCP client: the AI application that connects to the server.

### Ask your AI to install it

Copy this prompt into your AI assistant:

> Install the Archicad Tapir MCP server for my MCP client, following the instructions at https://github.com/SzamosiMate/tapir-archicad-MCP/blob/master/docs/setup-and-configuration.md. Help me verify that it can connect to my running Archicad instance.

### Install it yourself

If your client supports MCP bundles, download [tapir-archicad.mcpb](https://github.com/SzamosiMate/tapir-archicad-MCP/releases/latest/download/tapir-archicad.mcpb) and open it in your client. The client must be able to find `uv` on its PATH.

For other clients, follow the [manual setup instructions](docs/setup-and-configuration.md#manual-configuration). To let Claude Code track long-running commands automatically, [add the server directly to Claude Code](docs/setup-and-configuration.md#claude-code) even if you already configured Claude Desktop.

### Try it

With Archicad running, ask your assistant:

> What Archicad projects do I have open?

The assistant can list ready instances, their project names and ports, and report instances that are unavailable. If you have multiple projects open, specify the port when asking it to work on one.

## How it works

Your MCP client runs this server, which connects to Archicad through [`multiconn_archicad`](https://github.com/SzamosiMate/multiconn_archicad). The server exposes eight MCP tools for finding instances, searching and browsing commands, looking up their schemas, executing commands, checking long-running jobs, and reading, combining and saving their results. Your assistant can search for several workflow steps at once and narrow results by command group.

## Important to know

The server can create, modify, and delete model elements, export files, and interact with Teamwork. Project names, paths, and model data returned by commands are sent to your MCP client. Review changes made to your projects and use a copy when experimenting.

Available commands depend on your installed Archicad and Tapir versions. Instance discovery reports a missing Tapir add-on as unavailable and warns when the installed Tapir version differs from the version supported by the server.

## Documentation

See [Setup and configuration](docs/setup-and-configuration.md) for client setup, troubleshooting, server options, and HTTP transports.

See [Command discovery](docs/command-discovery.md) for keyword search, follow-up searches, and benchmarks.

See [Element queries](docs/setup-and-configuration.md#element-queries) for finding and filtering elements.

See [Results and SQL](docs/results-and-sql.md) for reusing results, long-running commands, SQL queries, and files. [SQL examples](docs/sql-examples.md) has complete workflows.

## Development and contributing

To develop the server, clone the repository and run `uv sync` from the project directory. Then configure your MCP client to run the Python interpreter from that checkout's virtual environment:

| Client setting | Windows | macOS |
| --- | --- | --- |
| Command | `<project>\.venv\Scripts\python.exe` | `<project>/.venv/bin/python` |
| Arguments | `-m`, `tapir_archicad_mcp.server` | `-m`, `tapir_archicad_mcp.server` |

Replace `<project>` with the absolute path to your checkout. This runs the local code instead of the published `uvx` package. Restart the server in your client after making changes. Run tests with `uv run pytest tests`.

See [CI and runner retries](docs/ci.md) for automatic recovery from macOS runner allocation failures on pull requests and master pushes. Design notes and test records are in [docs/internal](docs/internal/).

### Generated commands

The Archicad command registrations in `src/tapir_archicad_mcp/tools/generated/` are generated from the exact `multiconn-archicad` version pinned in `pyproject.toml`. See [Command metadata maintenance](.agents/skills/tapir-command-metadata/SKILL.md) for reviewing contracts and regenerating them.

### Contributions

Ideas, bug fixes, and small, focused improvements are welcome. For larger features, architectural changes, or major rewrites, please [open an issue](https://github.com/SzamosiMate/tapir-archicad-MCP/issues) to discuss the approach before investing in a pull request. I may prefer to work through those changes myself as part of understanding and shaping the design.

AI-assisted contributions are welcome. Please keep pull request descriptions short and in plain language: explain the problem, your solution, and how you checked it. For larger changes in particular, understand the proposed implementation and be ready to discuss the design and trade-offs.

## License and acknowledgments

This project is licensed under the [MIT License](LICENSE). The bundle icon uses the Tapir mark from [ENZYME-APD/tapir-archicad-automation](https://github.com/ENZYME-APD/tapir-archicad-automation) (`branding/logo/png/tapir_logo_black_512.png`), MIT, Copyright 2024 Enzyme APD.
