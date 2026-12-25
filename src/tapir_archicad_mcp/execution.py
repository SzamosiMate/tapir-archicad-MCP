"""Send a prepared call to Archicad, whole or in parts, and keep its answer on disk."""

import logging
import pickle
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import closing, contextmanager
from dataclasses import replace
from tempfile import TemporaryFile
from typing import IO, Any

from mcp.server.mcpserver.exceptions import ToolError
from multiconn_archicad.errors import AddOnCommandUnavailable, APIErrorBase
from pydantic import BaseModel

from tapir_archicad_mcp.context import get_header
from tapir_archicad_mcp.jobs import Job, JobSettings
from tapir_archicad_mcp.request_lifecycle import DispatchLifecycle, archicad_lock
from tapir_archicad_mcp.results.model import StoredResult
from tapir_archicad_mcp.results.normalize import normalize, skipped_response
from tapir_archicad_mcp.results.parts import Part, split, store_parts
from tapir_archicad_mcp.results.references import PreparedCall
from tapir_archicad_mcp.results.storage import ResultTooLarge, keep

log = logging.getLogger(__name__)


def execute(call: PreparedCall, job: Job, settings: JobSettings) -> StoredResult:
    command, axis = call.command, call.axis
    max_bytes = settings.max_result_bytes
    if axis is not None and axis.outcomes.slots and not any(slot.is_success for slot in axis.outcomes.slots):
        # Items were given, but none can be sent. A list that was empty from the start is for Tapir to answer.
        return keep(normalize(command, skipped_response(command, call.params), axis), max_bytes)

    if parts := split(call, settings.read_part_items):
        with (
            archicad_lock(call.port),
            DispatchLifecycle(command.name, call.port, job.handle),
            _answer_can_be_lost(),
            closing(_send_parts(call, parts)) as answers,
        ):
            result = store_parts(command, parts, answers, max_bytes, job.report)
    else:
        with archicad_lock(call.port), DispatchLifecycle(command.name, call.port, job.handle):
            raw = _send(call, call.params)
        result = normalize(command, raw, axis)
        with _answer_can_be_lost():
            result = keep(result, max_bytes)
    if call.not_sent:
        result = replace(result, summary={**result.summary, "notSent": call.not_sent})
    if call.ignored:
        result = replace(result, summary={**result.summary, "ignoredColumns": call.ignored})
    return result


@contextmanager
def _answer_can_be_lost() -> Iterator[None]:
    try:
        yield
    except ResultTooLarge as exc:
        # The command has already run, so do not suggest that nothing happened.
        raise ToolError(f"The command has finished in Archicad, but its answer is lost. {exc}") from None


def _send_parts(call: PreparedCall, parts: list[Part]) -> Iterator[tuple[Part, Any]]:
    """Send all parts at once, and yield each with its answer as soon as it arrives.

    Archicad runs one command at a time and lets the others wait, so no other command can run between them.
    """

    def send(part: Part) -> tuple[Part, IO[bytes] | ToolError]:
        try:
            answer = _send(call, part.params)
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


def _send(call: PreparedCall, params: BaseModel | None) -> Any:
    command = call.command
    arguments = {"params": params} if command.params_model else {}
    header = get_header(call.port)
    try:
        return command.callable(conn_header=header, **arguments)
    except AddOnCommandUnavailable as e:
        raise ToolError(
            f"Command '{command.name}' is not available in the installed Tapir Add-On on port {call.port}. "
            f"This indicates that the Tapir Add-On is outdated. "
            f"Please prompt the user to upgrade Tapir from https://github.com/ENZYME-APD/tapir-archicad-automation. "
            f"(Details: {e.message})"
        ) from e
    except APIErrorBase as e:
        raise ToolError(str(e)) from e
    except Exception as e:
        log.error(f"Error executing dispatched tool {command.name}: {e}")
        raise
