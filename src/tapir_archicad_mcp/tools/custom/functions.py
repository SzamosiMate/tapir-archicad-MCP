import asyncio
import inspect
import json
import logging
import pickle
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import closing, contextmanager
from dataclasses import replace
from tempfile import TemporaryFile
from typing import IO, Annotated, Any

from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult, ToolAnnotations
from multiconn_archicad import (
    APIResponseError,
    ConnHeader,
    ProductInfo,
    SoloProjectID,
    TapirInfo,
    TeamworkProjectID,
)
from multiconn_archicad.errors import AddOnCommandUnavailable, APIErrorBase

from tapir_archicad_mcp.app import mcp
from tapir_archicad_mcp.context import get_header, job_store_instance, multi_conn_instance
from tapir_archicad_mcp.jobs import Job, JobStatus, JobStore
from tapir_archicad_mcp.request_lifecycle import DispatchLifecycle, archicad_gate
from tapir_archicad_mcp.results.delivery import ResultMode, complete, deliver
from tapir_archicad_mcp.results.model import StoredResult
from tapir_archicad_mcp.results.normalize import normalize, skipped_response
from tapir_archicad_mcp.results.parts import Part, split, store_parts
from tapir_archicad_mcp.results.references import PreparedCall, prepare_call
from tapir_archicad_mcp.results.storage import ResultTooLarge, keep
from tapir_archicad_mcp.results.tables import expected_columns
from tapir_archicad_mcp.tool_results import build_result
from tapir_archicad_mcp.tools.custom.command_discovery import archicad_list_commands, command_groups
from tapir_archicad_mcp.tools.custom.models import (
    CommandSchema,
    DiscoveryResult,
    ProjectType,
    ReadyInstance,
    UnavailableInstance,
)
from tapir_archicad_mcp.tools.tool_registry import (
    ToolRegistryEntry,
    get_list_schemas,
    get_tool_entry,
    get_tool_input_schema,
    get_tool_output_schema,
)

log = logging.getLogger()


@mcp.tool(
    name="discovery_list_active_archicads",
    title="List Active Archicad Instances",
    description=(
        "Scans for and lists running Archicad instances. "
        "Returns 'active' (ready to receive commands with their target 'port') "
        "and 'unavailable' (instances that are unresponsive or missing the Tapir Add-On)."
    ),
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=True,
    ),
)
def list_active_archicads() -> DiscoveryResult:
    log.info("Executing list_active_archicads tool...")
    try:
        multi_conn = multi_conn_instance.get()
    except LookupError:
        log.error("CRITICAL: multi_conn_instance context variable not set. Lifespan manager may have failed.")
        raise RuntimeError("Server configuration error: could not access MultiConn instance.")

    multi_conn.refresh.all_ports()
    multi_conn.connect.all()

    active_instances: list[ReadyInstance] = []
    unavailable_instances: list[UnavailableInstance] = []

    for port, header in multi_conn.open_port_headers.items():
        if not isinstance(header.product_info, ProductInfo):
            unavailable_instances.append(_build_unresponsive_instance(header.product_info))
        elif (
            not isinstance(header.tapir_info, TapirInfo)
            or not header.tapir_info.is_installed
            or not header.tapir_info.version
        ):
            unavailable_instances.append(_build_missing_tapir_instance())
        else:
            active_instances.append(_build_ready_instance(int(port), header))

    log.info(f"Discovery complete: {len(active_instances)} ready, {len(unavailable_instances)} unavailable.")
    return DiscoveryResult(
        activeInstances=active_instances,
        unavailableInstances=unavailable_instances,
    )


def _build_unresponsive_instance(error: APIResponseError) -> UnavailableInstance:
    """Builds diagnostic info for an unresponsive Archicad instance."""
    return UnavailableInstance(
        reason="unresponsive",
        message=(
            f"Archicad API error: '{error.message}'. "
            "If the error message is actionable, please prompt the user to resolve it."
        ),
    )


def _build_missing_tapir_instance() -> UnavailableInstance:
    """Builds diagnostic info and installation instructions when Tapir is not installed."""
    return UnavailableInstance(
        reason="missing_tapir",
        message=(
            "Archicad was detected, but the Tapir Add-On is not installed. "
            "The Tapir Add-On is required for AI automation. "
            "Please prompt the user to download and install it from: "
            "https://github.com/ENZYME-APD/tapir-archicad-automation"
        ),
    )


def _build_ready_instance(port: int, header: ConnHeader) -> ReadyInstance:
    """Builds a ready-to-use Archicad instance metadata model."""
    project_id = header.archicad_id
    project_type: ProjectType = "untitled"
    project_path: str | None = None

    if isinstance(project_id, TeamworkProjectID):
        project_type = "teamwork"
        project_path = f"teamwork://{project_id.serverAddress}/{project_id.projectPath}"
    elif isinstance(project_id, SoloProjectID):
        project_type = "solo"
        project_path = project_id.projectPath

    tapir: TapirInfo = header.tapir_info

    return ReadyInstance(
        port=port,
        projectName=getattr(project_id, "projectName", "Untitled"),
        projectType=project_type,
        archicadVersion=str(header.product_info.version),
        tapirVersion=tapir.version,
        projectPath=project_path,
        warning=_get_tapir_version_warning(tapir),
    )


def _get_tapir_version_warning(tapir: TapirInfo) -> str | None:
    """Generates a diagnostic warning if the installed Tapir version differs from supported."""
    if tapir.is_older:
        return (
            f"Installed Tapir version ({tapir.version}) is older than supported ({tapir.requiredVersion}). "
            "Most commands will work, but newer commands or parameters may fail. "
            "If you encounter command errors, prompt the user to upgrade Tapir."
        )
    if tapir.is_newer:
        return (
            f"Installed Tapir version ({tapir.version}) is newer than supported ({tapir.requiredVersion}). "
            "Operations should proceed normally."
        )
    return None


mcp.add_tool(
    archicad_list_commands,
    name="archicad_list_commands",
    title="List Available Archicad Commands",
    description=(
        f"{inspect.getdoc(archicad_list_commands)}\n\n"
        f"Available groups: {', '.join(command_groups())}. "
        "Use archicad_get_command_schema before executing a selected command."
    ),
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)


MAX_OUTPUT_SCHEMA_CHARS = 20_000


def _bounded_output_schema(name: str) -> dict[str, Any] | str:
    schema = get_tool_output_schema(name)
    if (size := len(json.dumps(schema))) <= MAX_OUTPUT_SCHEMA_CHARS:
        return schema
    return (
        f"This schema is too large to show ({size // 1000} KB). Run the command for a few items with "
        "resultMode='handle': summary.tables then lists the columns they really have."
    )


@mcp.tool(
    name="archicad_get_command_schema",
    title="Get Archicad Command Schema",
    description=(
        "Retrieves the argument schema of an Archicad command, and under 'returns' the columns of each list it "
        "returns, as result_transform sees them. Set include_output for the full schema of the returned data, with "
        "its types and descriptions. "
        "Provide the exact 'command_name' obtained from 'archicad_list_commands'. "
        "CRITICAL: You MUST call this tool before executing 'archicad_call_tool' to ensure you provide "
        "the correct parameters. Do NOT guess or hallucinate parameters based on the command name."
    ),
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def archicad_get_command_schema(command_name: str, include_output: bool = False) -> CommandSchema:
    log.info(f"Executing archicad_get_command_schema for: {command_name}")
    try:
        schema = get_tool_input_schema(command_name)
    except ToolError:
        raise ToolError(
            f"Command '{command_name}' not found. Please use 'archicad_list_commands' "
            f"to verify the exact spelling of the command name."
        ) from None

    return CommandSchema(
        name=command_name,
        input_schema=schema,
        returns={field: expected_columns(schema) for field, schema in get_list_schemas(command_name).items()},
        output_schema=_bounded_output_schema(command_name) if include_output else None,
    )


@mcp.tool(
    name="archicad_call_tool",
    title="Execute Archicad API Command",
    description=(
        "Executes a specific Archicad API command by its 'name'. "
        "CRITICAL WORKFLOW: You MUST use 'archicad_get_command_schema' first to understand the exact "
        "JSON structure required for the 'arguments' parameter. "
        "The 'arguments' dictionary MUST contain a 'port' number (obtained from 'discovery_list_active_archicads'). "
        "Set resultMode='handle' to keep a result for reuse or for reading with result_read. "
        'Any value inside params can be replaced by a result reference {"$handle":"result:…","path":[...]}. '
        "The server substitutes the stored data at that path, so it must have the shape the command expects at "
        "that spot. Referencing a batch field forwards only its successful items. "
        "Use result_transform to filter, join or reshape results first. "
        "A call that uses a reference always returns a resultHandle, "
        'whose summary counts the outcomes; positions that were not sent read as {"skipped": ...}. '
        "Long executions return status='running' and a jobHandle; retrieve them with archicad_get_job. "
        "If a response is lost or cancelled, list jobs with archicad_get_job() before retrying a write. "
        "Cancelling this request does not cancel an admitted execution. "
        "A read of many items is sent in parts and shows its progress in archicad_get_job. Until it ends, it cannot be "
        "stopped and Archicad does nothing else, so ask the user before reading a very large project."
    ),
    annotations=ToolAnnotations(
        readOnlyHint=False,
        destructiveHint=True,
        idempotentHint=False,
        openWorldHint=True,
    ),
)
async def archicad_call_tool(
    name: str, arguments: dict, resultMode: ResultMode = ResultMode.AUTO
) -> Annotated[CallToolResult, dict]:
    entry = get_tool_entry(name)
    store = job_store_instance.get()
    mode = ResultMode(resultMode)

    prepared = await asyncio.to_thread(prepare_call, name, entry, arguments, store)
    job = store.submit(
        name,
        prepared.arguments.port,
        arguments,
        lambda handle: complete(
            _execute_tool(name, entry, prepared, store, handle),
            entry.metadata,
            mode,
            store.settings.result_budget,
            referenced=prepared.referenced,
        ),
    )
    return await deliver_job(store, job)


async def deliver_job(store: JobStore, job: Job) -> CallToolResult:
    """Wait for a new job up to the threshold, and deliver its result or its handle."""
    await store.wait(job)
    if job.status is JobStatus.RUNNING:
        return build_result(
            {
                "status": job.status.value,
                "jobHandle": job.handle,
                "command": job.command,
                **job.progress,
                "next": "Poll with archicad_get_job using this jobHandle.",
            }
        )
    if job.status is JobStatus.FAILED:
        raise ToolError(job.error["message"])
    return await asyncio.to_thread(deliver, job.result, job.result_handle)


def _execute_tool(
    name: str, tool_entry: ToolRegistryEntry, prepared: PreparedCall, store: JobStore, job_handle: str
) -> StoredResult:
    """Send the command, and keep its result on disk."""
    arguments = prepared.arguments
    port = arguments.port
    axis = prepared.axis
    schemas = get_list_schemas(name)
    max_bytes = store.settings.max_result_bytes
    if axis is not None and axis.outcomes.slots and not any(slot.is_success for slot in axis.outcomes.slots):
        # Items were given, but none can be sent. A list that was empty from the start is for Tapir to answer.
        return keep(normalize(tool_entry, skipped_response(tool_entry, arguments.params), axis, schemas), max_bytes)

    call_args: dict[str, Any] = {"conn_header": get_header(port)}
    if tool_entry.params_model:
        call_args["params"] = arguments.params
    if parts := split(tool_entry, call_args.get("params"), axis, store.settings.read_part_items):
        with (
            archicad_gate.alone(port),
            DispatchLifecycle(name, port, job_handle),
            _answer_can_be_lost(),
            closing(_send_parts(name, tool_entry, call_args, port, parts)) as answers,
        ):
            result = store_parts(
                tool_entry, parts, answers, schemas, max_bytes, lambda *done: store.report(job_handle, *done)
            )
    else:
        with archicad_gate.shared(port), DispatchLifecycle(name, port, job_handle):
            raw = _dispatch_command(name, tool_entry, call_args, port)
        result = normalize(tool_entry, raw, axis, schemas)
        with _answer_can_be_lost():
            result = keep(result, max_bytes)
    if prepared.not_sent:
        result = replace(result, summary={**result.summary, "notSent": prepared.not_sent})
    if prepared.ignored:
        result = replace(result, summary={**result.summary, "ignoredColumns": prepared.ignored})
    return result


@contextmanager
def _answer_can_be_lost() -> Iterator[None]:
    try:
        yield
    except ResultTooLarge as exc:
        # The command has already run, so do not suggest that nothing happened.
        raise ToolError(f"The command has finished in Archicad, but its answer is lost. {exc}") from None


def _send_parts(
    name: str, tool_entry: ToolRegistryEntry, call_args: dict, port: int, parts: list[Part]
) -> Iterator[tuple[Part, Any]]:
    """Send all parts at once, and yield each with its answer as soon as it arrives.

    Archicad runs one command at a time and lets the others wait, so no other command can run between them.
    """

    def send(part: Part) -> tuple[Part, IO[bytes] | ToolError]:
        try:
            answer = _dispatch_command(name, tool_entry, {**call_args, "params": part.params}, port)
        except ToolError as exc:
            return part, exc
        # Answers can arrive faster than they are stored, so they wait on disk.
        file = TemporaryFile()  # noqa: SIM115  load closes it
        pickle.dump(answer, file)
        return part, file

    def load(file: IO[bytes]) -> Any:
        with file:
            file.seek(0)
            return pickle.load(file)

    with ThreadPoolExecutor(len(parts), thread_name_prefix="TapirPart") as pool:
        for future in as_completed([pool.submit(send, part) for part in parts]):
            part, answer = future.result()
            yield part, answer if isinstance(answer, ToolError) else load(answer)


def _dispatch_command(name: str, tool_entry: ToolRegistryEntry, call_args: dict, port: int) -> Any:
    try:
        return tool_entry.callable(**call_args)
    except AddOnCommandUnavailable as e:
        raise ToolError(
            f"Command '{name}' is not available in the installed Tapir Add-On on port {port}. "
            f"This indicates that the Tapir Add-On is outdated. "
            f"Please prompt the user to upgrade Tapir from https://github.com/ENZYME-APD/tapir-archicad-automation. "
            f"(Details: {e.message})"
        ) from e
    except APIErrorBase as e:
        raise ToolError(str(e)) from e
    except Exception as e:
        log.error(f"Error executing dispatched tool {name}: {e}")
        raise


@mcp.tool(
    name="archicad_get_job",
    title="Get or List Archicad Jobs",
    description=(
        "With no job_handle, immediately lists all retained executions newest first, including fast, completed, "
        "and failed jobs, with command, port, timestamps, and a short argumentsPreview. "
        "A completed job also lists its resultHandle, even if its result was returned directly. "
        "Use this to recover after a lost response before retrying a write; similar calls may be ambiguous. "
        "With a job_handle, waits up to the configured threshold and returns running, completed with result, "
        "or failed with error. Polling never redispatches commands."
    ),
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
async def archicad_get_job(job_handle: str | None = None) -> Annotated[CallToolResult, dict]:
    store = job_store_instance.get()
    if job_handle is None:
        return build_result(store.list_jobs())
    job = store.get(job_handle)
    await store.wait(job)
    if job.status is JobStatus.RUNNING:
        return build_result({"jobHandle": job.handle, "status": job.status.value, **job.progress})
    if job.status is JobStatus.FAILED:
        return build_result({"jobHandle": job.handle, "status": job.status.value, "error": dict(job.error)})
    return await asyncio.to_thread(deliver, job.result, job.result_handle, job_handle=job.handle)
