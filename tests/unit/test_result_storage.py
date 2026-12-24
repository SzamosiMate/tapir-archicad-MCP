"""Retained results on disk: nothing changes on the way, and the limits count bytes."""

import gc
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ImageContent
from multiconn_archicad.utilities.results.batch_results import BatchResult, BatchSlot
from payloads import archicad_call_tool

from tapir_archicad_mcp.jobs import JobSettings
from tapir_archicad_mcp.results.model import GAP, Batch, ListSchema, StoredResult
from tapir_archicad_mcp.results.query import run_query
from tapir_archicad_mcp.results.storage import keep
from tapir_archicad_mcp.results.tables import Table, table_rows

LIMIT = 100_000_000
WALLS = ("elements_get_selected_elements", {"port": 19723})


def as_table(**options):
    return Table.model_validate({"$handle": "result:x", **options})


def elements(count, start=0):
    return [{"elementId": {"guid": f"{n:08d}-0000-4000-8000-000000000000"}} for n in range(start, start + count)]


def test_a_stored_result_reads_like_the_original():
    image = ImageContent(type="image", data="iVBORw0KGgo=", mime_type="image/png")
    data = {
        "name": "Épület \ud800 \u2028",
        "items": [{"a": {"b": [1, 2.5, None, True, 2**70]}}, "text", 7, None, [1, [2]], {}],
        "preview": image,
        "pages": [{"image": image, "n": 1}],
        "nothing": [],
        "tree": {"children": [{"children": []}]},
    }
    result = keep(StoredResult(data, {"kind": "ordinary"}), LIMIT)
    assert list(result.data) == list(data) and len(result.data) == len(data)
    for name, value in data.items():
        assert (list(result.data[name]) if isinstance(value, list) else result.data[name]) == value
    assert result.data["items"][2] == 7 and result.size > 0
    with pytest.raises(IndexError):
        result.data["items"][6]
    with pytest.raises(KeyError):
        result.data["missing"]


def test_a_stored_batch_keeps_positions_inputs_and_gaps():
    inputs = tuple(elements(3))
    slots = (BatchSlot.success({"n": 1}), BatchSlot.upstream_failed(), BatchSlot.failure("lost"))
    items = [{"n": 1}, GAP, {"error": {"code": 1, "message": "lost"}}]
    result = keep(StoredResult({"r": items}, {}, {"r": Batch(BatchResult(slots), inputs)}), LIMIT)
    batch = result.batches["r"]
    assert batch.inputs == inputs and [slot.is_success for slot in batch.outcomes.slots] == [True, False, False]
    assert list(batch.outcomes.successes) == [{"n": 1}]
    assert result.data["r"][1] is GAP
    records, _ = table_rows("t", as_table(), result)
    assert [record.get("error") for record in records] == [None, "not sent", "lost"]


def test_a_column_that_starts_late_keeps_its_place_and_its_guid_rule():
    """Tables are filled in one pass, so a column can first appear after thousands of rows."""
    guid = "f18fa98c-bfc2-4e15-8779-3d1e77606a31"
    late = [{"n": n, "id": None} for n in range(2500)] + [{"n": 2500, "id": guid, "extra": "x"}]
    result = run_query({"t": late, "u": [{"id": guid.upper()}]}, "select t.* from t join u on u.id = t.id")
    assert list(result.data["rows"]) == [{"row": 2500, "n": 2500, "id": guid, "extra": "x", "error": None}]
    assert result.summary["tables"]["rows"]["columns"] == ["row", "result.row", "n", "id", "extra", "error"]
    assert result.summary["sources"] == {"t": 2501, "u": 1}


def test_looking_for_a_list_does_not_load_it(monkeypatch):
    outcomes = BatchResult((BatchSlot.success(1),))
    result = keep(StoredResult({"r": [{"n": 1}], "n": 1}, {}, {"r": Batch(outcomes)}), LIMIT)
    monkeypatch.setattr("tapir_archicad_mcp.results.storage.StoredList.batch", None)
    monkeypatch.setattr("tapir_archicad_mcp.results.storage.Storage.read", None)
    assert "r" in result.batches and "n" not in result.batches
    assert "n" in result.data and "x" not in result.data


def test_several_queries_can_read_one_result_at_the_same_time():
    source = keep(StoredResult({"e": elements(5000)}, {}, schemas={"e": ListSchema()}), LIMIT)

    def count(_):
        records, possible = table_rows("t", as_table(), source)
        sql = "select count(distinct `elementId.guid`) as value from t"
        return run_query({"t": records}, sql, {"t": possible}).data["rows"][0]

    with ThreadPoolExecutor(4) as pool:
        assert list(pool.map(count, range(8))) == [5000] * 8


def test_the_database_is_closed_as_soon_as_nothing_uses_the_result():
    # Without the garbage collector, which runs late.
    gc.disable()
    try:
        result = keep(StoredResult({"e": elements(3)}, {}), LIMIT)
        items = result.data["e"]
        database = items._storage._db
        del result
        assert len(list(items)) == 3
        del items
        with pytest.raises(sqlite3.ProgrammingError, match="closed"):
            database.execute("select 1")
    finally:
        gc.enable()


@pytest.mark.asyncio
async def test_an_answer_that_does_not_fit_says_that_the_command_ran(job_store, fake_archicad):
    job_store.settings = JobSettings(max_result_bytes=50_000)
    fake_archicad.on_tapir_command("GetSelectedElements", {"elements": elements(5000)})
    with pytest.raises(ToolError, match=r"has finished in Archicad.*results may take"):
        await archicad_call_tool(*WALLS)


@pytest.mark.asyncio
async def test_the_oldest_results_make_room_for_new_ones(job_store, fake_archicad):
    fake_archicad.on_tapir_command("GetSelectedElements", {"elements": elements(2000)})
    handles = [(await archicad_call_tool(*WALLS, "handle"))["resultHandle"]]
    size = job_store.get_result(handles[0]).size
    job_store.settings = JobSettings(max_result_bytes=int(size * 2.5))
    for _ in range(3):
        handles.append((await archicad_call_tool(*WALLS, "handle"))["resultHandle"])
    for handle in handles[:2]:
        with pytest.raises(ToolError, match="expired"):
            job_store.get_result(handle)
    assert all(len(job_store.get_result(handle).result.data["elements"]) == 2000 for handle in handles[2:])
