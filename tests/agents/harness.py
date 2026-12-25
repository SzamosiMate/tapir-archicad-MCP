"""Lets agents solve the tasks with the server as it is in this folder, and scores them.

    uv run python tests/agents/harness.py serve                         keep this running
    uv run python tests/agents/harness.py prepare --port 19725 RUN…     a property and a prompt per run
    uv run python tests/agents/harness.py schemas                       the form of the answers, for the agents
    uv run python tests/agents/harness.py score --port 19725 ROUND      ROUND.json holds what the agents answered
    uv run python tests/agents/harness.py clean --port 19725            remove what the runs made

A run is called round-model-task-number, such as a-haiku-rooms-1. Every run gets a server process of its own over
stdio, as in a real client. All its calls are logged in .tmp/agent-tests/calls/RUN.jsonl.
"""

import argparse
import asyncio
import json
import re
import sys
import time

import building
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from tasks import RUNS, TASKS, csv_of, elements_with_ids, property_of, xlsx_of

CALLS = building.STATE / "calls"
PROMPTS = building.STATE / "prompts"
TOOLS = building.STATE / "tools.md"
# A server that was not used for this long is stopped.
IDLE_SECONDS = 600
ROOT = building.STATE.parents[1]
PYTHON = (ROOT / ".venv" / "Scripts" / "python.exe").as_posix() if sys.platform == "win32" else sys.executable

PROMPT = """You operate Archicad through the tools of an MCP server. Your run is called {run}.

First read {tools}. It holds the descriptions and arguments of all tools, and it is your only documentation.

Call a tool with the Bash tool, giving its arguments as JSON between the two EOF lines:

{python} {call} {run} TOOL_NAME <<'EOF'
{{"argument": "value"}}
EOF

Rules:
- Every step is one such call. Do not write scripts, do not calculate or process results outside of the tools, and do
  not guess.
- Do not read any other file of this computer, and do not use tools whose names start with mcp__.
- Several other agents work in the same project. Change only what your task names, and delete nothing.

The project is on port {port}. Our building consists of the elements whose element ID starts with "K-". The element ID
is the field id in the element details. Our zones have numbers such as K1.03a (storey 1, room 03a). Storeys are 0, 1 and
2. All other elements belong to other buildings or to other agents, so leave them out.

Your task:
{text}

Work with as few calls and as little output as you can, but make sure that the answer is right. In the field trouble,
say in two or three sentences which part of the tools or their descriptions confused you or cost you extra calls, with
the exact words of an error if there was one. Say "none" if nothing did."""


# One server process per run.


class Session:
    def __init__(self) -> None:
        self.requests: asyncio.Queue = asyncio.Queue()
        self.task = asyncio.create_task(self.work())

    async def work(self) -> None:
        parameters = StdioServerParameters(command=PYTHON, args=["-m", "tapir_archicad_mcp.server"], cwd=str(ROOT))
        async with stdio_client(parameters) as (read, write), ClientSession(read, write) as client:
            await client.initialize()
            while True:
                try:
                    tool, arguments, done = await asyncio.wait_for(self.requests.get(), IDLE_SECONDS)
                except TimeoutError:
                    return
                try:
                    done.set_result(await call(client, tool, arguments))
                except Exception as exc:  # noqa: BLE001 - every error is an answer
                    done.set_result((f"{type(exc).__name__}: {exc}", True))


async def call(client: ClientSession, tool: str, arguments: dict) -> tuple:
    if tool == "tools":
        tools = (await client.list_tools()).tools
        return [{"name": t.name, "description": t.description, "arguments": t.input_schema} for t in tools], False
    result = await client.call_tool(tool, arguments)
    return "".join(getattr(part, "text", "[image]") for part in result.content), bool(result.is_error)


sessions: dict[str, Session] = {}


async def ask(run: str, tool: str, arguments: dict) -> tuple:
    session = sessions.get(run)
    if session is None or session.task.done():
        session = sessions[run] = Session()
    done = asyncio.get_running_loop().create_future()
    await session.requests.put((tool, arguments, done))
    await asyncio.wait({done, session.task}, return_when=asyncio.FIRST_COMPLETED)
    return done.result() if done.done() else ("The server process ended.", True)


async def handle(request):
    from starlette.responses import Response

    run, tool = request.path_params["run"], request.path_params["tool"]
    body, started = (await request.body()).decode("utf-8", "replace"), time.time()
    try:
        text, failed = await ask(run, tool, json.loads(body or "{}"))
    except json.JSONDecodeError as exc:
        text, failed = f"The arguments are not valid JSON: {exc}", True
    entry = {"time": started, "seconds": round(time.time() - started, 2), "tool": tool, "failed": failed}
    with (CALLS / f"{run}.jsonl").open("a", encoding="utf-8") as file:
        file.write(json.dumps(entry | {"arguments": body, "answer": text}, ensure_ascii=False) + "\n")
    return Response(text, media_type="text/plain; charset=utf-8")


async def serve() -> None:
    import uvicorn
    from starlette.applications import Starlette
    from starlette.routing import Route

    CALLS.mkdir(parents=True, exist_ok=True)
    tools, _ = await ask("describe", "tools", {})
    text = "\n\n".join(
        f"## {tool['name']}\n\n{tool['description']}\n\nArguments: {json.dumps(tool['arguments'], ensure_ascii=False)}"
        for tool in tools
    )
    TOOLS.write_text(text, encoding="utf-8")
    print(f"Ready, {len(tools)} tools.", flush=True)
    app = Starlette(routes=[Route("/{run}/{tool}", handle, methods=["POST"])])
    await uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=8950, log_level="warning")).serve()


# Before and after.


def task_of(run: str) -> str:
    return run.split("-")[2]


def prepare(project, port: int, runs: list[str]) -> None:
    writing = [run for run in runs if TASKS[task_of(run)].writes]
    if writing:
        building.create_properties(project, RUNS, [property_of(run) for run in writing])
    PROMPTS.mkdir(parents=True, exist_ok=True)
    for run in runs:
        for old in (CALLS / f"{run}.jsonl", csv_of(run), xlsx_of(run)):
            old.unlink(missing_ok=True)
        text = TASKS[task_of(run)].text
        names = {"{run}": run, "{property}": property_of(run), "{csv}": csv_of(run).as_posix()}
        names |= {"{xlsx}": xlsx_of(run).as_posix(), "{file}": (building.STATE / "lock groups.xlsx").as_posix()}
        names["{codes}"] = (building.STATE / "equipment codes.xlsx").as_posix()
        for name, value in names.items():
            text = text.replace(name, value)
        client = (ROOT / "tests" / "agents" / "call.py").as_posix()
        prompt = PROMPT.format(run=run, tools=TOOLS.as_posix(), python=PYTHON, call=client, port=port, text=text)
        (PROMPTS / f"{run}.md").write_text(prompt, encoding="utf-8")
    print(f"{len(runs)} prompts in {PROMPTS}")


def schemas() -> dict[str, dict]:
    """The form of the answer to each task, for the program that starts the agents."""
    result = {}
    for name, task in TASKS.items():
        fields = task.answer | {"trouble": {"type": "string"}}
        result[name] = {"type": "object", "properties": fields, "required": list(fields)}
    return result


def calls_of(run: str) -> list[dict]:
    path = CALLS / f"{run}.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


FUNCTIONS = re.compile(r"\b(regexp\w*|outline|st_\w+|num|median|stddev)\b", re.IGNORECASE)


def score(project, round_: str) -> None:
    path = building.STATE / f"{round_}-scores.json"
    if path.exists():
        # What the runs wrote may be cleaned up by now, and a second check would call them wrong.
        sys.exit(f"{round_} is already scored. Delete {path} to score it again.")
    answers = json.loads((building.STATE / f"{round_}.json").read_text(encoding="utf-8"))
    right = json.loads((building.STATE / "building.json").read_text(encoding="utf-8"))["answers"]
    results = []
    for entry in answers:
        run, answer = entry["run"], entry["answer"]
        if answer is None:
            problems = ["the agent gave no answer"]
        else:
            try:
                problems = TASKS[task_of(run)].check(answer, run, project, right)
            except (KeyError, TypeError, IndexError) as exc:
                problems = [f"could not be checked: {type(exc).__name__} {exc}"]
        calls = calls_of(run)
        queries = [entry["arguments"] for entry in calls if entry["tool"] == "result_transform"]
        results.append(
            {
                "run": run,
                "right": not problems,
                "problems": problems,
                "calls": len(calls),
                "failed": [entry["answer"][:400] for entry in calls if entry["failed"]],
                "queries": len(queries),
                "characters": sum(len(str(entry["answer"])) for entry in calls),
                "functions": sorted({name.lower() for query in queries for name in FUNCTIONS.findall(query)}),
                "trouble": (answer or {}).get("trouble"),
            }
        )
    path.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    for result in results:
        print(
            f"{result['run']:26} {'right' if result['right'] else 'WRONG'}  calls {result['calls']:3} "
            f"failed {len(result['failed']):2} kB {result['characters'] // 1000:4}  {'; '.join(result['problems'])[:230]}"
        )
    print(f"{sum(result['right'] for result in results)} of {len(results)} right")


def clean(project) -> None:
    slabs = elements_with_ids(project, "Slab")
    # Only the slabs of runs have such an ID, for example a-haiku-merge-1-Tile.
    made = [element for element, detail in slabs if re.match(r"[a-z]+-[a-z]+-(merge|shafts)-\d+", detail["id"])]
    building.delete(project, made)
    building.remove_properties(project, RUNS)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["serve", "prepare", "schemas", "score", "clean"])
    parser.add_argument("names", nargs="*")
    parser.add_argument("--port", type=int, default=19723)
    arguments = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if arguments.action == "serve":
        asyncio.run(serve())
    elif arguments.action == "prepare":
        prepare(building.Project(arguments.port), arguments.port, arguments.names)
    elif arguments.action == "schemas":
        print(json.dumps(schemas()))
    elif arguments.action == "score":
        score(building.Project(arguments.port), arguments.names[0])
    else:
        clean(building.Project(arguments.port))
