"""Large reads in parts: the same result as one call, and nothing else runs between the parts."""

import asyncio
import json
import time
from contextlib import closing
from threading import Barrier, Event, Lock
from weakref import WeakSet

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from multiconn_archicad.errors import TapirCommandError
from multiconn_archicad.utilities.results.batch_results import BatchResult, BatchSlot
from payloads import archicad_call_tool

from tapir_archicad_mcp.app import mcp
from tapir_archicad_mcp.jobs import JobSettings
from tapir_archicad_mcp.request_lifecycle import ArchicadGate
from tapir_archicad_mcp.results.model import Batch
from tapir_archicad_mcp.results.parts import MAX_PARTS, Part, can_split, split
from tapir_archicad_mcp.tools.custom import functions
from tapir_archicad_mcp.tools.tool_registry import get_tool_entry

READ = "properties_get_property_values_of_elements"
WRITE = "properties_set_property_values_of_elements"
FIELD = "propertyValuesForElements"
PROPERTY = {"propertyId": {"guid": "f18fa98c-bfc2-4e15-8779-3d1e77606a31"}}


def guid(n):
    return f"{n:08d}-0000-4000-8000-000000000000"


def elements(count):
    return [{"elementId": {"guid": guid(n)}} for n in range(count)]


def number(element):
    return int(element["elementId"]["guid"][:8])


class Archicad:
    """Answers each element with its own number."""

    def __init__(self, fake):
        self.sizes = []
        self.lock = Lock()
        self.before = lambda command, numbers: None
        fake.core.post_tapir_command = self.answer

    def answer(self, command, parameters):
        if command != "GetPropertyValuesOfElements":
            self.before(command, [])
            return {"executionResults": [{"success": True}] * len(parameters["elementPropertyValues"])}
        numbers = [number(element) for element in parameters["elements"]]
        with self.lock:
            self.sizes.append(len(numbers))
        replaced = self.before(command, numbers)
        return replaced or {FIELD: [{"propertyValues": [{"propertyValue": {"value": str(n)}}]} for n in numbers]}


@pytest.fixture
def archicad(fake_archicad, job_store):
    job_store.settings = JobSettings(read_part_items=5)
    return Archicad(fake_archicad)


async def read(items, mode="handle"):
    return await archicad_call_tool(
        READ, {"port": 19723, "params": {"elements": items, "properties": [PROPERTY]}}, mode
    )


async def write():
    values = [{**elements(1)[0], **PROPERTY, "propertyValue": {"value": "x"}}]
    return await archicad_call_tool(WRITE, {"port": 19723, "params": {"elementPropertyValues": values}})


async def transform(sql, **tables):
    response = await mcp.call_tool("result_transform", {"tables": tables, "sql": sql})
    return json.loads(response.content[0].text)


@pytest.mark.asyncio
async def test_parts_give_the_same_result_as_one_call(archicad, job_store):
    source = await read(elements(23))
    assert sorted(archicad.sizes) == [3, 5, 5, 5, 5]
    # Rows with a null are not sent, but keep their position.
    sql = (
        "select case when row in (0, 6, 7, 8, 9, 10, 11, 22) then null else `elementId.guid` end as `elementId.guid` "
        "from t"
    )
    rows = await transform(sql, t={"$handle": source["resultHandle"]})
    reference = {"$handle": rows["resultHandle"], "path": ["rows"]}
    answers = []
    for size in (5, 5000):
        archicad.sizes.clear()
        job_store.settings = JobSettings(read_part_items=size)
        response = await read(reference)
        result = job_store.get_result(response["resultHandle"]).result
        batch = result.batches[FIELD]
        states = [slot.state for slot in batch.outcomes.slots]
        answers.append((sorted(archicad.sizes), response["summary"], list(result.data[FIELD]), states, batch.inputs))
    parts, whole = answers
    assert (parts[0], whole[0]) == ([5, 5, 5], [15])
    assert parts[1:] == whole[1:]
    assert parts[1]["outcomes"] == {"success": 15, "failed": 0, "upstream_failed": 8}


@pytest.mark.asyncio
async def test_all_parts_wait_in_archicad_at_the_same_time(archicad):
    everyone = Barrier(5)
    archicad.before = lambda *_: everyone.wait(5) and None
    result = await read(elements(23), "inline")
    assert [item["propertyValues"][0]["propertyValue"]["value"] for item in result[FIELD]] == [
        str(n) for n in range(23)
    ]


@pytest.mark.asyncio
async def test_a_late_part_does_not_hold_back_the_others(archicad, job_store):
    job_store.settings = JobSettings(read_part_items=5, async_threshold_seconds=0.2)
    release = Event()
    archicad.before = lambda _command, numbers: release.wait(5) and None if 0 in numbers else None
    started = await read(elements(23))
    assert started["progress"]["itemsDone"] == 18
    release.set()
    job = job_store.get(started["jobHandle"])
    await job_store.wait(job)
    items = job.result.result.data[FIELD]
    assert [item["propertyValues"][0]["propertyValue"]["value"] for item in items] == [str(n) for n in range(23)]


@pytest.mark.asyncio
async def test_a_write_waits_until_the_last_part_is_answered(archicad, job_store):
    log, started, release = [], Event(), Event()

    def before(command, numbers):
        started.set()
        if numbers and numbers[0] == 20:
            release.wait(5)
        log.append(command[:3])

    archicad.before = before
    reading = asyncio.create_task(read(elements(23)))
    await asyncio.to_thread(started.wait, 5)
    writing = asyncio.create_task(write())
    await asyncio.sleep(0.1)
    assert "Set" not in log and not writing.done()
    release.set()
    await asyncio.gather(reading, writing)
    assert log == ["Get"] * 5 + ["Set"]


@pytest.mark.asyncio
async def test_parts_wait_for_the_commands_before_them(archicad):
    log, started, release = [], Event(), Event()

    def before(command, _numbers):
        if command.startswith("Set"):
            started.set()
            release.wait(5)
        log.append(command[:3])

    archicad.before = before
    writing = asyncio.create_task(write())
    await asyncio.to_thread(started.wait, 5)
    reading = asyncio.create_task(read(elements(23)))
    await asyncio.sleep(0.1)
    assert log == []
    release.set()
    await asyncio.gather(reading, writing)
    assert log == ["Set"] + ["Get"] * 5


class Answer:
    pass


def test_answers_that_wait_are_not_in_memory(monkeypatch):
    sent, in_memory = [], WeakSet()

    def dispatch(*_):
        answer = Answer()
        in_memory.add(answer)
        sent.append(1)
        return answer

    monkeypatch.setattr(functions, "_dispatch_command", dispatch)
    parts = [Part(None, None, n) for n in range(20)]
    with closing(functions._send_parts("read", None, {}, 19723, parts)) as answers:
        received = [next(answers)]
        end = time.monotonic() + 5
        while (len(sent) < 20 or in_memory) and time.monotonic() < end:
            time.sleep(0.01)
        assert (len(sent), len(in_memory)) == (20, 0)
        received += answers
    assert sorted(part.start for part, _ in received) == list(range(20))
    assert all(isinstance(answer, Answer) for _, answer in received)


def test_the_gate_is_per_archicad_and_opens_after_an_error():
    gate = ArchicadGate()
    with pytest.raises(ValueError), gate.alone(1), gate.shared(2), gate.alone(3):
        raise ValueError
    with gate.shared(1), gate.shared(1), gate.shared(3):
        pass


@pytest.mark.asyncio
async def test_a_failed_part_does_not_lose_the_others(archicad, job_store):
    def before(_command, numbers):
        if 5 in numbers:
            raise TapirCommandError(message="not this one", code=-7)
        return {FIELD: []} if 10 in numbers else None

    archicad.before = before
    response = await read(elements(23))
    assert response["summary"]["outcomes"] == {"success": 13, "failed": 10, "upstream_failed": 0}
    assert {(group["code"], group["count"]) for group in response["summary"]["errorGroups"]} == {(-7, 5), (0, 5)}
    items = job_store.get_result(response["resultHandle"]).result.data[FIELD]
    assert "not this one" in items[5]["error"]["message"]
    assert items[10]["error"]["message"] == "Archicad returned 0 results for 5 items."
    # The failed rows can be read again, because each knows its element.
    failed = await transform(
        "select `elementId.guid` from t where error is not null", t={"$handle": response["resultHandle"]}
    )
    archicad.before = lambda *_: None
    again = await read({"$handle": failed["resultHandle"], "path": ["rows"]})
    assert again["summary"]["outcomes"]["success"] == 10


@pytest.mark.asyncio
async def test_a_read_fails_when_every_part_fails(archicad):
    def before(*_):
        raise TapirCommandError(message="nothing works", code=-7)

    archicad.before = before
    with pytest.raises(ToolError, match="nothing works"):
        await read(elements(23))


@pytest.mark.asyncio
async def test_a_read_that_does_not_fit_says_so_and_opens_the_gate(archicad, job_store):
    job_store.settings = JobSettings(read_part_items=500, max_result_bytes=50_000)
    with pytest.raises(ToolError, match=r"has finished in Archicad.*results may take"):
        await read(elements(2000))
    job_store.settings = JobSettings()
    await write()


@pytest.mark.asyncio
async def test_progress_is_reported(archicad, job_store):
    job_store.settings = JobSettings(read_part_items=5, async_threshold_seconds=0.2)
    release = Event()
    archicad.before = lambda _command, numbers: release.wait(5) and None if 10 in numbers else None
    started = await read(elements(23))
    assert (started["status"], started["progress"]) == ("running", {"itemsDone": 18, "itemsTotal": 23})
    polled = json.loads((await mcp.call_tool("archicad_get_job", {"job_handle": started["jobHandle"]})).content[0].text)
    assert polled["progress"]["itemsDone"] == 18
    assert job_store.list_jobs()["jobs"][0]["progress"]["itemsTotal"] == 23
    release.set()
    job = job_store.get(started["jobHandle"])
    await job_store.wait(job)
    assert "progress" not in job.summary()


def test_only_plain_reads_are_split(fake_archicad):
    def names(*commands):
        return [can_split(get_tool_entry(name)) for name in commands]

    assert names(READ, "elements_get_details_of_elements") == [True, True]
    # A write is one undo step, and connections are a second list next to the results.
    assert names(WRITE, "elements_get_element_connections", "elements_get_selected_elements") == [False] * 3


def test_a_very_long_list_gets_larger_parts_instead_of_more(fake_archicad):
    count = MAX_PARTS * 2 + 1
    entry = get_tool_entry(READ)
    params = entry.params_model.model_construct(elements=list(range(count)), properties=[])
    axis = Batch(BatchResult(tuple(BatchSlot.success(None) for _ in range(count))), tuple(range(count)))
    parts = split(entry, params, axis, 1)
    assert len(parts) <= MAX_PARTS
    assert [n for part in parts for n in part.params.elements] == list(range(count))
    assert split(entry, params, axis, count) == []
