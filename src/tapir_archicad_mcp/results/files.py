"""Tables in files: SQLite for large or lasting data, Excel for people, CSV for other programs."""

import csv
import datetime
import os
import re
import sqlite3
import uuid
import zipfile
from collections.abc import Callable, Iterable, Iterator
from contextlib import closing, contextmanager, suppress
from itertools import chain, zip_longest
from pathlib import Path
from typing import Annotated, Any

from mcp.server.mcpserver.exceptions import ToolError
from openpyxl import Workbook, load_workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter
from openpyxl.utils.exceptions import InvalidFileException
from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from tapir_archicad_mcp.results.database import DatabaseTable, FileRows, fill_table, guid_rule, quote, read_only, until
from tapir_archicad_mcp.results.storage import is_full, open_database, too_large

_EXCEL_ROWS, _EXCEL_COLUMNS, _EXCEL_TEXT = 1_048_576, 16_384, 32_767
_NOT_IN_EXCEL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
_NOT_IN_SHEET_NAME = re.compile(r"[][:*?/\\]")
Rows = Iterable[tuple]


def _file_path(value: str) -> str:
    path = Path(value).expanduser()
    if not path.is_absolute():
        raise ValueError("Give the full path of the file.")
    if path.suffix.lower() not in FORMATS:
        raise ValueError(f"The file name must end in one of {', '.join(FORMATS)}.")
    return str(path)


class FileTable(BaseModel):
    """One table in a file."""

    model_config = ConfigDict(extra="forbid")

    file: Annotated[str, AfterValidator(_file_path)] = Field(
        description="Full path, ending in .db (SQLite), .xlsx (Excel) or .csv."
    )
    table: str | None = Field(
        None, min_length=1, max_length=100, description="Table of a .db file or sheet of an .xlsx file."
    )

    @property
    def path(self) -> Path:
        return Path(self.file)

    @property
    def format(self) -> str:
        return self.path.suffix.lower()


@contextmanager
def _explained(path: Path) -> Iterator[None]:
    """Say which file is the problem, and what to do about it."""
    try:
        yield
    except FileNotFoundError:
        missing = "file" if path.parent.is_dir() else "folder"
        raise ToolError(f"The {missing} does not exist: {path if missing == 'file' else path.parent}") from None
    except PermissionError:
        raise ToolError(f"No access to {path}. If it is open in another program, such as Excel, close it.") from None
    except UnicodeDecodeError:
        raise ToolError(f"{path} is not in UTF-8. In Excel, save it as 'CSV UTF-8', or use .xlsx.") from None
    except (InvalidFileException, zipfile.BadZipFile, KeyError, csv.Error, SyntaxError) as exc:
        raise ToolError(f"{path} is not a readable {path.suffix} file: {exc}") from None
    except sqlite3.Error as exc:
        raise ToolError(f"{path}: {exc}") from None
    except OSError as exc:
        raise ToolError(f"{path}: {exc.strerror or exc}") from None


# Reading.


def open_table(source: FileTable, deadline: float) -> DatabaseTable | FileRows:
    """A table that is queried where it is, or rows to load until the deadline. Empty rows take time too."""
    if source.format == ".db":
        with _explained(source.path):
            return DatabaseTable(source.path, _database_table(source))
    with _explained(source.path):
        rows = until(deadline, _csv_rows(source) if source.format == ".csv" else _excel_rows(source))
        header = _header(source.path, next(rows, ()))
    return FileRows([name for name in header if name], _records(source.path, header, rows))


def _database_table(source: FileTable) -> str:
    with source.path.open("rb"), closing(sqlite3.connect(read_only(source.path), uri=True)) as db:
        names = [
            name
            for (name,) in db.execute("select name from sqlite_master where type in ('table', 'view') order by name")
            if not name.startswith("sqlite_")
        ]
    return _choose(source, names)


def _choose(source: FileTable, names: list[str]) -> str:
    if source.table is None and len(names) == 1:
        return names[0]
    # Neither SQLite nor Excel tells upper and lower case apart.
    found = [name for name in names if source.table is not None and name.lower() == source.table.lower()]
    if not found:
        raise ToolError(f"Choose a table of {source.path}: {names}.")
    return found[0]


def _records(path: Path, header: list[str | None], rows: Rows) -> Iterator[dict[str, Any]]:
    """The rows below the column names. An empty cell is null. Empty rows at the end are left out."""
    empty = 0
    with _explained(path):
        for row in rows:
            if all(value is None for value in row):
                empty += 1
                continue
            # Between other rows they stay, so that every row keeps its position.
            yield from (_record(path, header, ()) for _ in range(empty))
            empty = 0
            yield _record(path, header, row)


def _header(path: Path, row: tuple) -> list[str | None]:
    names = [None if value is None else str(value).strip() for value in row]
    used = [name.lower() for name in names if name]
    if not used:
        raise ToolError(f"{path}: the first row must hold the column names.")
    if repeated := sorted({name for name in used if used.count(name) > 1}):
        raise ToolError(f"{path}: the first row must hold different column names. Repeated: {repeated}.")
    return names


def _record(path: Path, header: list[str | None], row: tuple) -> dict[str, Any]:
    record = {}
    for index, (name, value) in enumerate(zip_longest(header, row)):
        if name:
            record[name] = value
        elif value is not None:
            raise ToolError(f"{path}: column {get_column_letter(index + 1)} has values, but no name in the first row.")
    return record


def _csv_rows(source: FileTable) -> Iterator[tuple]:
    # The parser refuses fields over 128 KB, which a list as JSON can exceed.
    csv.field_size_limit(2**31 - 1)
    with source.path.open(encoding="utf-8-sig", newline="") as file:
        first = file.readline()
        # Excel writes a semicolon where the comma is the decimal sign.
        delimiter = max(",;\t", key=lambda option: len(next(csv.reader([first], delimiter=option), [])))
        file.seek(0)
        for row in csv.reader(file, delimiter=delimiter):
            yield tuple(value or None for value in row)


def _excel_rows(source: FileTable) -> Iterator[tuple]:
    """Excel stores the last value of a formula next to it. The two are read side by side to find a missing one."""
    with (
        source.path.open("rb") as file,
        source.path.open("rb") as again,
        closing(load_workbook(file, read_only=True, data_only=True)) as book,
        closing(load_workbook(again, read_only=True)) as formulas,
    ):
        name = _choose(source, [sheet.title for sheet in book.worksheets])
        # Some programs store a wrong size of the sheet, which would cut off cells.
        for sheet in (book[name], formulas[name]):
            sheet.reset_dimensions()
        for cells, originals in zip(book[name].iter_rows(), formulas[name].iter_rows(), strict=True):
            yield tuple(map(_excel_value, cells, originals))


def _excel_value(cell: Any, original: Any) -> Any:
    value = cell.value
    if value is None:
        # A calculated empty text has a type of its own.
        if original.value is not None and cell.data_type == "n":
            raise ToolError(
                f"The formula in cell {original.coordinate} has no calculated value. Open the file in Excel and save it."
            )
        return None
    if cell.data_type == "e":
        # Such as #N/A of a lookup without a match.
        return None
    if isinstance(value, datetime.datetime):
        return value.isoformat(" ").removesuffix(" 00:00:00")
    if isinstance(value, (datetime.date, datetime.time, datetime.timedelta)):
        return str(value)
    return value


# Writing.


def save_table(
    records: Iterable[dict[str, Any]], target: FileTable, *, overwrite: bool, max_bytes: int
) -> dict[str, Any]:
    """Write all columns except the row number, and the error only if there is one."""
    name = target.table or "result"
    with _explained(target.path):
        if not target.path.parent.is_dir():
            raise FileNotFoundError
        if target.format != ".db" and target.path.exists() and not overwrite:
            raise _exists(target.path)
    with closing(open_database(max_bytes)) as db:
        try:
            columns, count = fill_table(db, "source", records)
        except sqlite3.Error as exc:
            raise too_large(max_bytes) if is_full(exc) else ToolError(f"The table cannot be saved: {exc}") from None
        if not count:
            raise ToolError("The table has no rows, so nothing was saved.")
        columns = columns[1:]
        if not db.execute("select 1 from source where error is not null limit 1").fetchone():
            columns.remove("error")
        select = f"select {', '.join(map(quote, columns))} from source order by row"
        with _explained(target.path):
            WRITERS[target.format](db, select, columns, count, target.path, name, overwrite)
    saved = {"file": str(target.path), "table": name, "rows": count, "columns": columns}
    if target.format == ".csv":
        del saved["table"]
    return saved


def _exists(path: Path) -> ToolError:
    return ToolError(f"{path} exists. Choose another name, or set overwrite to true to replace it.")


def _delete_if_empty(path: Path) -> None:
    """Clean up after a failure, but keep what another program or save has put there in the meantime."""
    with suppress(OSError):
        if not path.stat().st_size:
            path.unlink()


def _write_database(
    db: sqlite3.Connection, select: str, columns: list[str], count: int, path: Path, name: str, overwrite: bool
) -> None:
    is_new = not path.exists()
    db.execute("attach ? as target", (str(path),))
    try:
        # One transaction, so a failure leaves the file as it was.
        db.execute("begin immediate")
        exists = db.execute(
            "select type from target.sqlite_master where type in ('table', 'view') and name = ? collate nocase", (name,)
        ).fetchone()
        if exists and not overwrite:
            raise ToolError(f"{path} has a table {name!r}. Choose another name, or set overwrite to true.")
        if exists:
            db.execute(f"drop {exists[0]} target.{quote(name)}")
        declared = [quote(column) + guid_rule(db, "source", column) for column in columns]
        db.execute(f"create table target.{quote(name)} ({', '.join(declared)})")
        db.execute(f"insert into target.{quote(name)} {select}")
        db.execute("commit")
    except BaseException:
        if db.in_transaction:
            db.execute("rollback")
        db.execute("detach target")
        if is_new:
            _delete_if_empty(path)
        raise


def _whole_file(write: Callable[[Path, str, list[str], Rows], None]) -> Callable:
    """Write next to the target and move it there at the end, so a failure leaves the old file."""

    def writer(
        db: sqlite3.Connection, select: str, columns: list[str], count: int, path: Path, name: str, overwrite: bool
    ) -> None:
        if path.suffix.lower() == ".xlsx":
            _check_excel(columns, count, name)
        unfinished = path.with_name(f".{uuid.uuid4().hex}{path.suffix}")
        claimed = False
        try:
            write(unfinished, name, columns, db.execute(select))
            if not overwrite:
                # Another save may have finished in the meantime. Only one can create the file.
                try:
                    path.open("x").close()
                except FileExistsError:
                    raise _exists(path) from None
                claimed = True
            os.replace(unfinished, path)
        except BaseException:
            unfinished.unlink(missing_ok=True)
            if claimed:
                _delete_if_empty(path)
            raise

    return writer


def _write_csv(path: Path, name: str, columns: list[str], rows: Rows) -> None:
    # With the mark at the start of the file, Excel reads accented letters correctly.
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        csv.writer(file).writerows(chain([columns], rows))


def _check_excel(columns: list[str], count: int, name: str) -> None:
    if count >= _EXCEL_ROWS or len(columns) > _EXCEL_COLUMNS:
        raise ToolError(f"{count:,} rows and {len(columns):,} columns do not fit on an Excel sheet. Save it as .db.")
    if len(name) > 31 or _NOT_IN_SHEET_NAME.search(name):
        raise ToolError(f"{name!r} cannot be the name of a sheet: use up to 31 characters, without []:*?/\\.")


def _write_excel(path: Path, name: str, columns: list[str], rows: Rows) -> None:
    book = Workbook(write_only=True)
    sheet = book.create_sheet(name)
    sheet.freeze_panes = "A2"

    def cell(value: Any, column: str, row: int) -> Any:
        if not isinstance(value, str):
            return value
        if len(value) > _EXCEL_TEXT or _NOT_IN_EXCEL.search(value):
            raise ToolError(
                f"Row {row} of column {column!r} holds a text that Excel cannot store: it is longer than "
                f"{_EXCEL_TEXT:,} characters or has a control character. Leave it out, or save as .db."
            )
        text = WriteOnlyCell(sheet, value)
        # Text stays text, also when a person edits the cell: 001, or something that starts with =.
        text.data_type = "s"
        text.quotePrefix = True
        return text

    try:
        header = [cell(column, column, 0) for column in columns]
        for title in header:
            title.font = Font(bold=True)
        sheet.append(header)
        for number, row in enumerate(rows, 1):
            sheet.append([cell(value, column, number) for value, column in zip(row, columns, strict=True)])
        book.save(path)
    except BaseException:
        # An unfinished sheet still holds a temporary file open.
        sheet.close()
        raise


FORMATS = (".db", ".xlsx", ".csv")
WRITERS = {".db": _write_database, ".xlsx": _whole_file(_write_excel), ".csv": _whole_file(_write_csv)}
