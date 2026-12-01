"""Write records back out in the workbook layout: "PMR Internal" and GPPB "PMR"."""

from io import BytesIO

from django.conf import settings
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import column_index_from_string, get_column_letter

from .columns import GPPB_COLUMNS, INTERNAL_COLUMNS, INTERNAL_GROUPS
from .models import Record

THIN = Side(style="thin", color="999999")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEADER_FILL = PatternFill("solid", fgColor="D9E1F2")
SECTION_FILL = PatternFill("solid", fgColor="FCE4D6")
BOLD = Font(bold=True)
WRAP = Alignment(wrap_text=True, vertical="top")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)

FORMATS = {"date": "mm/dd/yyyy", "money": "#,##0.00", "computed": "#,##0.00", "percent": "0.00%", "days": "0"}
WIDTHS = {"date": 12, "money": 14, "computed": 14, "percent": 10, "days": 10, "choice": 22, "text": 22, "docdate": 22}


def _value(record, col):
    value = getattr(record, col.field)
    if value in (None, ""):
        return None
    if col.kind == "percent":
        return float(value)
    if hasattr(value, "quantize"):
        return float(value)
    return value


def _sheet(ws, columns, records, title, as_of, groups):
    letters = [get_column_letter(i + 1) for i in range(len(columns))]
    position = {col.letter: letters[i] for i, col in enumerate(columns)}
    last = letters[-1]

    ws["A2"] = settings.AGENCY_NAME or "<<Name of Agency>>"
    ws["A2"].font = Font(bold=True, size=12)
    ws["A3"] = f"{title} as of {as_of:%B %d, %Y}"
    ws["A3"].font = Font(bold=True, size=12)

    for first, end, label in groups:
        if first in position and end in position:
            ws.merge_cells(f"{position[first]}4:{position[end]}4")
            cell = ws[f"{position[first]}4"]
            cell.value, cell.font, cell.alignment, cell.fill = label, BOLD, CENTER, HEADER_FILL

    for letter, col in zip(letters, columns):
        cell = ws[f"{letter}5"]
        cell.value, cell.font, cell.alignment, cell.fill, cell.border = col.header, BOLD, CENTER, HEADER_FILL, BORDER
        ws.column_dimensions[letter].width = 40 if col.field == "project" else WIDTHS.get(col.kind, 18)
    ws.row_dimensions[5].height = 75
    ws.freeze_panes = "C6"

    funds_col = position.get("AF")
    amount_col = get_column_letter(column_index_from_string(funds_col) + 1) if funds_col else None
    row = 6
    for section, label in Record.Section.choices:
        ws.merge_cells(f"A{row}:{last}{row}")
        cell = ws[f"A{row}"]
        cell.value, cell.font, cell.fill = label.upper(), BOLD, SECTION_FILL
        row += 1
        rows = [r for r in records if r.section == section]
        for record in rows:
            for letter, col in zip(letters, columns):
                cell = ws[f"{letter}{row}"]
                cell.value = _value(record, col)
                cell.border, cell.alignment = BORDER, WRAP
                if col.kind in FORMATS:
                    cell.number_format = FORMATS[col.kind]
            row += 1

        if funds_col:
            abc = sum((r.abc_total or 0) for r in rows)
            contract = sum((r.contract_total or 0) for r in rows)
            if section == Record.Section.COMPLETED:
                totals = [
                    ("Total Allotted Budget of Procurement Activities", abc),
                    ("Total Contract Price of Procurement Activities Conducted", contract),
                    ("Total Savings (Total Allotted Budget - Total Contract Price)", abc - contract),
                ]
            else:
                totals = [("Total Allotted Budget of On-going Procurement Activities", abc)]
            for text, amount in totals:
                ws[f"{funds_col}{row}"] = text
                ws[f"{funds_col}{row}"].font = BOLD
                ws[f"{funds_col}{row}"].alignment = WRAP
                ws[f"{amount_col}{row}"] = float(amount)
                ws[f"{amount_col}{row}"].number_format = FORMATS["money"]
                ws[f"{amount_col}{row}"].font = BOLD
                row += 1
        row += 1


def build_workbook(records, as_of):
    records = list(records)
    wb = Workbook()
    internal = wb.active
    internal.title = "PMR Internal"
    _sheet(internal, INTERNAL_COLUMNS, records, "Procurement Monitoring Report", as_of, INTERNAL_GROUPS)
    _sheet(wb.create_sheet("PMR"), GPPB_COLUMNS, records, "Procurement Monitoring Report", as_of, INTERNAL_GROUPS)
    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
