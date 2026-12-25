"""Tables in files: what is saved comes back, and a problem names the file and what to do."""

import json
import sqlite3
import zipfile
from contextlib import closing
from pathlib import Path
from time import sleep

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from openpyxl import Workbook, load_workbook
from payloads import archicad_call_tool
from pydantic import ValidationError

from tapir_archicad_mcp.app import mcp
from tapir_archicad_mcp.jobs import JobSettings
from tapir_archicad_mcp.results import files
from tapir_archicad_mcp.results.files import FileTable, save_table
from tapir_archicad_mcp.results.query import run_query

GUID = "f18fa98c-bfc2-4e15-8779-3d1e77606a31"
ROWS = [
    {"id.guid": GUID, "code": "001", "area": 2.5, "count": 3, "parts[]": '[{"n": 1}]', "note": "=1+1"},
    {"id.guid": GUID.upper(), "code": 'É; "x",\ny', "area": 3.0, "count": 4, "parts[]": "[]", "note": None},
]
LIMIT = 100_000_000


def save(path, records=ROWS, overwrite=False, **target):
    return save_table(records, FileTable(file=str(path), **target), overwrite=overwrite, max_bytes=LIMIT)


def query(sql, path, **target):
    return list(run_query({"t": FileTable(file=str(path), **target)}, sql).data["rows"])


def workbook(path, *rows, sheets=("Sheet",)):
    book = Workbook()
    book.active.title = sheets[0]
    for name in sheets[1:]:
        book.create_sheet(name)
    for row in rows:
        book.worksheets[0].append(row)
    book.save(path)
    return path


@pytest.mark.parametrize("ending", [".db", ".xlsx"])
def test_a_table_comes_back_unchanged(tmp_path, ending):
    path = tmp_path / f"Házak & más #1{ending}"
    saved = save(path, table="Falak 1")
    assert saved == {"file": str(path), "table": "Falak 1", "rows": 2, "columns": list(ROWS[0])}
    assert query("select * from t", path) == [
        {
            "row": index,
            "id": {"guid": row["id.guid"]},
            **{name: row[name] for name in ("code", "area", "count")},
            "parts": json.loads(row["parts[]"]),
            "note": row["note"],
            "error": None,
        }
        for index, row in enumerate(ROWS)
    ]
    # 3.0 / 2 must not become 1, and a GUID matches in either case.
    sql = f"select area / 2 as half from t where `id.guid` = '{GUID}'"
    assert query(sql, path) == [{"half": 1.25}, {"half": 1.5}]


def test_a_csv_file_holds_text(tmp_path):
    path = tmp_path / "a.csv"
    assert "table" not in save(path)
    assert path.read_bytes().startswith(b"\xef\xbb\xbfid.guid,code,area")
    assert query("select code, area, num(area) as n, note from t", path) == [
        {"code": "001", "area": "2.5", "n": 2.5, "note": "=1+1"},
        {"code": ROWS[1]["code"], "area": "3.0", "n": 3.0, "note": None},
    ]


@pytest.mark.parametrize("text", ["a;b\n1,5;x\n", "a\tb\n1,5\tx\n", 'a,b\r\n"1,5",x\r\n'])
def test_a_csv_file_may_use_other_separators(tmp_path, text):
    path = tmp_path / "a.csv"
    path.write_text(text, encoding="utf-8", newline="")
    assert query("select a, b from t", path) == [{"a": "1,5", "b": "x"}]


def test_text_stays_text_when_it_is_edited_in_excel(tmp_path):
    save(tmp_path / "a.xlsx")
    sheet = load_workbook(tmp_path / "a.xlsx").active
    assert sheet.freeze_panes == "A2"
    assert (sheet["B2"].value, sheet["B2"].data_type, sheet["B2"].quotePrefix) == ("001", "s", True)
    assert (sheet["F2"].value, sheet["F2"].data_type) == ("=1+1", "s")


def test_the_error_is_saved_only_when_there_is_one(tmp_path):
    save(tmp_path / "a.db", [{"a": 1}, {"error": "lost"}])
    assert query("select a, error from t", tmp_path / "a.db") == [
        {"a": 1, "error": None},
        {"a": None, "error": "lost"},
    ]
    assert save(tmp_path / "b.db", [{"a": 1, "error": None}])["columns"] == ["a"]
    with pytest.raises(ToolError, match="no rows"):
        save(tmp_path / "c.db", [])


@pytest.mark.parametrize("ending", [".db", ".xlsx", ".csv"])
def test_replacing_needs_overwrite_and_a_failure_keeps_the_old_file(tmp_path, ending):
    path = tmp_path / f"a{ending}"
    save(path, [{"a": "old"}])

    def broken():
        yield {"a": "new"}
        raise ToolError("broken")

    with pytest.raises(ToolError, match="overwrite"):
        save(path, [{"a": "new"}])
    with pytest.raises(ToolError, match="broken"):
        save(path, broken(), overwrite=True)
    assert query("select a from t", path) == [{"a": "old"}]
    save(path, [{"a": "new"}], overwrite=True)
    assert query("select a from t", path) == [{"a": "new"}]
    assert [file.name for file in tmp_path.iterdir()] == [path.name]


@pytest.mark.parametrize("ending", [".xlsx", ".csv"])
def test_a_file_that_appears_during_a_save_is_not_replaced(tmp_path, ending):
    path = tmp_path / f"a{ending}"

    def slow():
        save(path, [{"a": "first"}])
        yield {"a": "second"}

    with pytest.raises(ToolError, match="overwrite"):
        save(path, slow())
    assert query("select a from t", path) == [{"a": "first"}]
    assert [file.name for file in tmp_path.iterdir()] == [path.name]


@pytest.mark.parametrize("meanwhile", [True, False])
def test_a_failed_save_deletes_only_its_own_new_file(tmp_path, monkeypatch, meanwhile):
    path = tmp_path / "a.db"
    exists = Path.exists

    def then_another_save(self):
        monkeypatch.setattr(Path, "exists", exists)
        found = exists(self)
        if meanwhile:
            save(path, [{"a": 1}], table="other")
        monkeypatch.setattr(files, "guid_rule", broken)
        return found

    def broken(*_):
        raise ToolError("broken")

    monkeypatch.setattr(Path, "exists", then_another_save)
    with pytest.raises(ToolError, match="broken"):
        save(path, [{"a": 2}])
    assert path.exists() == meanwhile
    if meanwhile:
        assert query("select a from t", path) == [{"a": 1}]


def test_a_database_holds_several_tables(tmp_path):
    path = tmp_path / "a.db"
    save(path, [{"a": 1}], table="walls")
    save(path, [{"a": 2}], table="zones")
    with pytest.raises(ToolError, match=r"Choose a table.*'walls', 'zones'"):
        query("select a from t", path)
    tables = {name: FileTable(file=str(path), table=name) for name in ("walls", "ZONES")}
    sql = "select w.a, z.a as b from walls w, zones z"
    assert list(run_query(tables, sql).data["rows"]) == [{"a": 1, "b": 2}]


def test_a_query_cannot_change_a_file(tmp_path):
    path = tmp_path / "a.db"
    save(path, [{"a": 1}])
    before = path.read_bytes()
    for sql in ("delete from t", "drop table file0.result", "update file0.result set a = 2"):
        with pytest.raises(ToolError):
            query(sql, path)
    assert path.read_bytes() == before


def test_views_and_tables_of_other_programs_can_be_read(tmp_path):
    path = tmp_path / "a.db"
    with sqlite3.connect(path) as db:
        db.execute("create table keyed (k text primary key, v) without rowid")
        db.execute("insert into keyed values ('x', 1)")
        db.execute("create view doubled as select k, v * 2 as v from keyed")
    db.close()
    assert query("select k, v from t", path, table="keyed") == [{"k": "x", "v": 1}]
    assert query("select k, v from t", path, table="doubled") == [{"k": "x", "v": 2}]


def test_rows_of_other_programs_are_counted_from_zero(tmp_path):
    path = tmp_path / "a.db"
    with closing(sqlite3.connect(path)) as db:
        db.execute("create table t (id integer primary key, room)")
        db.executemany("insert into t values (?, ?)", [(9, "South"), (5, "North")])
        db.execute("create table empty (id integer primary key)")
        db.commit()
    rows = [{"row": 0, "room": "North"}, {"row": 1, "room": "South"}]
    assert query("select row, room from t order by row", path, table="t") == rows
    assert query("select row, id from t", path, table="empty") == []


@pytest.mark.parametrize("ending", [".xlsx", ".csv"])
def test_a_file_without_rows_keeps_its_columns(tmp_path, ending):
    path = tmp_path / f"a{ending}"
    if ending == ".csv":
        path.write_text("room,net area\n", encoding="utf-8")
    else:
        workbook(path, ["room", "net area"])
    result = run_query({"t": FileTable(file=str(path))}, "select room, `net area` from t")
    assert result.summary["tables"]["rows"] == {"rows": 0, "columns": ["row", "room", "net area", "error"]}


def test_excel_values_become_what_a_query_expects(tmp_path):
    from datetime import date, datetime, time

    morning = datetime.fromisoformat("2026-12-24 08:30")

    header = ["day", "moment", "time", "yes", "missing", "whole", "mixed", None]
    path = workbook(
        tmp_path / "a.xlsx",
        header,
        [date(2026, 12, 24), morning, time(8, 30), True, "#N/A", 3, 3],
        [None] * 8,
        [None, None, None, None, None, 4, 1.5],
    )
    first, empty, second = query("select * from t", path)
    assert first["day"] == "2026-12-24" and first["moment"] == "2026-12-24 08:30:00" and first["time"] == "08:30:00"
    assert (first["yes"], first["missing"], first["whole"], first["mixed"]) == (1, None, 3, 3.0)
    assert type(first["whole"]) is int and type(first["mixed"]) is float
    assert (empty["row"], empty["whole"]) == (1, None)
    assert (second["row"], second["whole"]) == (2, 4)


@pytest.mark.parametrize("ending", [".db", ".xlsx", ".csv"])
def test_an_empty_row_keeps_the_position_of_the_others(tmp_path, ending):
    save(tmp_path / f"a{ending}", [{"code": code} for code in (None, "A", None, None, "B")])
    assert [row["code"] for row in query("select code from t order by row", tmp_path / f"a{ending}")] == [
        *(None, "A", None, None, "B")
    ]


def test_empty_rows_at_the_end_are_left_out(tmp_path):
    book = workbook(tmp_path / "a.xlsx", ["a", "b"], [1, 2], [None, None], [None, None])
    (tmp_path / "a.csv").write_text("a,b\n1,2\n,\n\n", encoding="utf-8")
    assert len(query("select a from t", book)) == len(query("select a from t", tmp_path / "a.csv")) == 1


@pytest.mark.parametrize("ending", [".csv", ".xlsx"])
def test_loading_empty_rows_counts_as_query_time(tmp_path, ending):
    path = tmp_path / f"a{ending}"
    if ending == ".csv":
        path.write_text("a,b\n1,2\n" + ",\n" * 200_000, encoding="utf-8")
    else:
        # Excel stores the number of a row, so all rows above it are read as empty ones.
        book = Workbook()
        book.active.append(["a", "b"])
        book.active.cell(200_000, 1, 1)
        book.save(path)
    with pytest.raises(ToolError, match="Loading table 't' took longer than the 0.05 seconds"):
        run_query({"t": FileTable(file=str(path))}, "select a from t", max_seconds=0.05)
    # On Windows, this fails while the file is still open.
    path.unlink()


def test_opening_a_file_counts_as_query_time(tmp_path, monkeypatch):
    path = workbook(tmp_path / "a.xlsx", ["a"], [1])

    def slow(*args, **kwargs):
        sleep(0.1)
        return load_workbook(*args, **kwargs)

    monkeypatch.setattr(files, "load_workbook", slow)
    with pytest.raises(ToolError, match="Loading table 't' took longer"):
        run_query({"t": FileTable(file=str(path))}, "select a from t", max_seconds=0.1)


def test_formulas_give_the_value_that_excel_stored(tmp_path):
    path = workbook(tmp_path / "a.xlsx", ["a", "b"], ["=1/4", '=IF(TRUE,"","x")'])
    with pytest.raises(ToolError, match="formula in cell A2 has no calculated value.*save it"):
        query("select a from t", path)
    # What Excel writes when it saves the same cells.
    stored = tmp_path / "saved.xlsx"
    with zipfile.ZipFile(path) as old, zipfile.ZipFile(stored, "w") as new:
        for name in old.namelist():
            text = old.read(name)
            if name.endswith("sheet1.xml"):
                for empty in (b"<v />", b"<v></v>", b"<v/>"):
                    text = text.replace(b"</f>" + empty, b"</f><v>0.25</v>", 1)
                text = text.replace(b'<c r="B2"', b'<c r="B2" t="str"')
            new.writestr(name, text)
    assert query("select a, b from t", stored) == [{"a": 0.25, "b": None}]


@pytest.mark.parametrize(
    "rows,message",
    [
        ([["a", "A"], [1, 2]], "Repeated: \\['a'\\]"),
        ([["a", None], [1, 2]], "column B has values, but no name"),
        ([[None, None], [1, 2]], "must hold the column names"),
        ([], "must hold the column names"),
    ],
)
def test_a_sheet_needs_column_names(tmp_path, rows, message):
    with pytest.raises(ToolError, match=message):
        query("select a from t", workbook(tmp_path / "a.xlsx", *rows))


def test_sheets_are_chosen_by_name(tmp_path):
    path = workbook(tmp_path / "a.xlsx", ["a"], [1], sheets=("Rooms", "Notes"))
    with pytest.raises(ToolError, match=r"'Rooms', 'Notes'"):
        query("select a from t", path)
    assert query("select a from t", path, table="rooms") == [{"a": 1}]


@pytest.mark.parametrize(
    "value,message", [("a\x01", "control character"), ("x" * 40_000, "32,767 characters")], ids=["control", "long"]
)
def test_text_that_excel_would_change_is_refused(tmp_path, value, message):
    with pytest.raises(ToolError, match=f"Row 1 of column 'a'.*{message}"):
        save(tmp_path / "a.xlsx", [{"a": value}])
    assert not list(tmp_path.iterdir())
    save(tmp_path / "a.db", [{"a": value}])
    assert query("select a from t", tmp_path / "a.db") == [{"a": value}]


def test_what_does_not_fit_on_a_sheet_is_refused(tmp_path, monkeypatch):
    path = tmp_path / "a.xlsx"
    with pytest.raises(ToolError, match="'Level 1/2' cannot be the name of a sheet"):
        save(path, table="Level 1/2")
    monkeypatch.setattr(files, "_EXCEL_ROWS", 2)
    with pytest.raises(ToolError, match=r"2 rows .* do not fit on an Excel sheet. Save it as .db"):
        save(path)
    assert not list(tmp_path.iterdir())


def test_a_file_that_is_open_in_excel_is_explained(tmp_path, monkeypatch):
    path = tmp_path / "a.xlsx"
    save(path, [{"a": "old"}])

    def locked(*args, **kwargs):
        raise PermissionError(13, "Permission denied")

    with monkeypatch.context() as patch:
        patch.setattr(files.os, "replace", locked)
        with pytest.raises(ToolError, match="open in another program, such as Excel, close it"):
            save(path, [{"a": "new"}], overwrite=True)
    with monkeypatch.context() as patch:
        patch.setattr(files, "load_workbook", locked)
        with pytest.raises(ToolError, match="open in another program, such as Excel, close it"):
            query("select a from t", path)
    assert query("select a from t", path) == [{"a": "old"}]
    assert [file.name for file in tmp_path.iterdir()] == [path.name]


@pytest.mark.parametrize("ending", [".db", ".xlsx", ".csv"])
def test_missing_and_damaged_files_are_named(tmp_path, ending):
    path = tmp_path / f"a{ending}"
    with pytest.raises(ToolError, match="The file does not exist"):
        query("select 1 from t", path)
    with pytest.raises(ToolError, match="The folder does not exist"):
        save(tmp_path / "missing" / path.name)
    path.write_bytes("é".encode("cp1250") * 5000)
    with pytest.raises(ToolError, match=path.name):
        query("select 1 from t", path)
    path.write_bytes("é".encode("cp1250") * 5000)
    if ending == ".db":
        with pytest.raises(ToolError, match="not a database"):
            save(path, overwrite=True)
        assert path.exists()


@pytest.mark.parametrize("file", ["rooms.xlsx", str(Path.home() / "a.txt")])
def test_a_file_needs_a_full_path_and_a_known_ending(file):
    with pytest.raises(ValidationError, match="full path|must end in"):
        FileTable(file=file)


async def call(tool, **arguments):
    return json.loads((await mcp.call_tool(tool, arguments)).content[0].text)


@pytest.mark.asyncio
async def test_a_result_goes_to_a_file_and_back_to_a_command(job_store, fake_archicad, tmp_path):
    job_store.settings = JobSettings(allow_files=True)
    fake_archicad.on_tapir_command("GetSelectedElements", {"elements": [{"elementId": {"guid": GUID}}]})
    result = await archicad_call_tool("elements_get_selected_elements", {"port": 19723}, "handle")
    file = {"file": str(tmp_path / "a.xlsx"), "table": "walls"}
    table = {"$handle": result["resultHandle"]}
    assert await call("result_save", table=table, to=file) == {**file, "rows": 1, "columns": ["elementId.guid"]}
    with pytest.raises(Exception, match="overwrite"):
        await call("result_save", table=table, to=file)
    sql = "select f.`elementId.guid` from f join h on h.`elementId.guid` = f.`elementId.guid`"
    answer = await call("result_transform", tables={"f": file, "h": table}, sql=sql)
    assert answer["summary"]["preview"] == [{"elementId": {"guid": GUID}}]
    assert answer["summary"]["sources"] == {"f": 1, "h": 1}
    fake_archicad.on_tapir_command("RefreshElements", {"executionResults": [{"success": True}]})
    rows = {"$handle": answer["resultHandle"], "path": ["rows"]}
    await archicad_call_tool("elements_refresh_elements", {"port": 19723, "params": {"elements": rows}})
    assert fake_archicad.calls[-1] == ("RefreshElements", {"elements": [{"elementId": {"guid": GUID}}]})


@pytest.mark.asyncio
async def test_files_are_refused_over_http(job_store, fake_archicad, tmp_path):
    fake_archicad.on_tapir_command("GetSelectedElements", {"elements": [{"elementId": {"guid": GUID}}]})
    result = await archicad_call_tool("elements_get_selected_elements", {"port": 19723}, "handle")
    file, table = {"file": str(tmp_path / "a.db")}, {"$handle": result["resultHandle"]}
    with pytest.raises(Exception, match="runs over HTTP"):
        await call("result_save", table=table, to=file)
    with pytest.raises(Exception, match="runs over HTTP"):
        await call("result_transform", tables={"f": file}, sql="select 1 as a")
    assert not list(tmp_path.iterdir())
