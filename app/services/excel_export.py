"""Raporların Excel (xlsx) biçiminde yazılması (openpyxl)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HEADER_FILL = PatternFill("solid", start_color="1F3A5F", end_color="1F3A5F")
HEADER_FONT = Font(bold=True, color="FFFFFF")
TITLE_FONT = Font(bold=True, size=13)


def excel_safe(value):
    """openpyxl "=" ile başlayan metni formül olarak yazar; kullanıcı verisinden
    gelen böyle metinler (formül enjeksiyonu) düz metne çevrilir."""
    if isinstance(value, str) and value.startswith("="):
        return "'" + value
    return value


@dataclass
class Sheet:
    """Çalışma kitabındaki tek bir sayfa: başlık bilgileri ve tablo."""

    title: str
    headers: list[str]
    rows: list[list] = field(default_factory=list)
    info: list[tuple[str, object]] = field(default_factory=list)


def write_workbook(path: Path, sheets: list[Sheet]) -> Path:
    workbook = Workbook()
    workbook.remove(workbook.active)
    for sheet in sheets:
        ws = workbook.create_sheet(title=sheet.title[:31])
        ws.cell(row=1, column=1, value=sheet.title).font = TITLE_FONT
        row_no = 2
        for label, value in sheet.info:
            ws.cell(row=row_no, column=1, value=label).font = Font(bold=True)
            ws.cell(row=row_no, column=2, value=excel_safe(value))
            row_no += 1
        header_row = row_no + 1
        for col, header in enumerate(sheet.headers, start=1):
            cell = ws.cell(row=header_row, column=col, value=header)
            cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
            cell.alignment = Alignment(horizontal="center")
        for offset, values in enumerate(sheet.rows, start=1):
            for col, value in enumerate(values, start=1):
                ws.cell(row=header_row + offset, column=col, value=excel_safe(value))
        ws.freeze_panes = ws.cell(row=header_row + 1, column=1)
        for col in range(1, len(sheet.headers) + 1):
            values = [sheet.headers[col - 1]] + [
                r[col - 1] for r in sheet.rows if len(r) >= col]
            width = max(len(str(v)) for v in values if v is not None) + 2
            ws.column_dimensions[get_column_letter(col)].width = min(max(width, 8), 50)
    workbook.save(str(path))
    return path
