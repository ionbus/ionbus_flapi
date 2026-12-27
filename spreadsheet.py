"""Spreadsheet exports for trusted numbers and untrusted text."""

from __future__ import annotations

import csv
import re
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal
from io import StringIO
from itertools import chain
from numbers import Real
from pathlib import Path
from tempfile import TemporaryFile
from typing import Any

from pandas import isna
from pandas.api.types import is_scalar

# Match grid_download.js, including full-width formula characters.
_FORMULA = re.compile(r"^[\s\x00-\x1f\ufeff]*[=+@\-＝＋－＠]|^[\t\r\n]")
_ROWS = Iterable[Iterable[object]]


def _missing(value: object) -> bool:
    if isinstance(value, Decimal):
        return value.is_nan()
    return is_scalar(value) and bool(isna(value))


def _csv_cell(value: object) -> object:
    if _missing(value):
        return None
    if value is None or isinstance(value, (Real, Decimal)):
        return value
    text = str(value)
    return "'" + text if _FORMULA.match(text) else text


def csv_chunks(header: Iterable[object], rows: _ROWS) -> Iterator[bytes]:
    """Yield UTF-8 CSV with a BOM and formula protection on headers and data."""
    buffer = StringIO()
    buffer.write("\ufeff")
    writer = csv.writer(buffer)
    for row in chain((header,), rows):
        writer.writerow(map(_csv_cell, row))
        if buffer.tell() >= 65536:
            yield buffer.getvalue().encode()
            buffer.seek(0)
            buffer.truncate()
    if buffer.tell():
        yield buffer.getvalue().encode()


def append_xlsx_row(sheet: Any, values: Iterable[object]) -> None:
    """Append literal text, including strings beginning with an equals sign."""
    from openpyxl.cell import WriteOnlyCell  # noqa: PLC0415
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE  # noqa: PLC0415

    cells = []
    for value in values:
        if _missing(value):
            cells.append(None)
        elif isinstance(value, datetime) and value.tzinfo is not None:
            cells.append(value.astimezone(timezone.utc).replace(tzinfo=None))
        elif isinstance(value, str):
            cell = WriteOnlyCell(
                sheet, value=ILLEGAL_CHARACTERS_RE.sub("", value)
            )
            cell.data_type = "s"
            cells.append(cell)
        else:
            cells.append(value)
    sheet.append(cells)


@contextmanager
def write_only_workbook() -> Iterator[Any]:
    """Close openpyxl's temporary sheet writers even if a row source fails."""
    from openpyxl import Workbook  # noqa: PLC0415

    book = Workbook(write_only=True)
    try:
        yield book
    finally:
        for sheet in book:
            # Successful save already closes and removes the sheet files.
            # openpyxl provides no public discard method for unsaved sheets.
            writer = getattr(sheet, "_writer", None)
            if writer and not sheet.closed:
                sheet.close()
            if writer and getattr(writer, "out", None):
                if Path(writer.out).exists():
                    writer.cleanup()
        book.close()


def xlsx_chunks(
    header: Iterable[object], rows: _ROWS, *, sheet_limit: int = 1048576
) -> Iterator[bytes]:
    """Spool a workbook to disk, repeating the header on each new sheet."""
    if not 2 <= sheet_limit <= 1048576:
        raise ValueError("Sheet limit must include a header and data row")
    titles = tuple(header)
    with TemporaryFile() as output:
        with write_only_workbook() as book:
            sheet = book.create_sheet()
            append_xlsx_row(sheet, titles)
            for i, row in enumerate(rows):
                if i and i % (sheet_limit - 1) == 0:
                    sheet = book.create_sheet()
                    append_xlsx_row(sheet, titles)
                append_xlsx_row(sheet, row)
            book.save(output)
        output.seek(0)
        yield from iter(lambda: output.read(65536), b"")
