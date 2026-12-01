"""Read an existing PMR workbook (the "PMR Internal" layout) into the database.

The file is processed in memory and is not saved. Every row is added as a
record. Each record remembers a fingerprint of the row it came from, so
uploading the same file again does not add those rows a second time. Rows
that are exactly the same in the file are all kept (a PR can have several
lines).
"""

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from django.db import transaction
from openpyxl import load_workbook
from openpyxl.utils import column_index_from_string, range_boundaries
from openpyxl.utils.datetime import from_excel

from .columns import ANCHORS, DROPDOWN_COLUMNS, INTERNAL_COLUMNS
from .models import DropdownOption, Record

PREFERRED_SHEET = "PMR Internal"
SKIP_KINDS = {"days", "percent", "computed"}
DATE_FORMATS = ["%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%B %d, %Y", "%b %d, %Y", "%B %d %Y", "%d-%b-%Y", "%m-%d-%Y"]
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec"
DATE_IN_TEXT = re.compile(
    rf"((?:{MONTHS})\.?\s+\d{{1,2}},?\s+\d{{4}}|\d{{1,2}}/\d{{1,2}}/\d{{2,4}}|\d{{4}}-\d{{2}}-\d{{2}})",
    re.IGNORECASE,
)
NOT_APPLICABLE = {"", "n/a", "na", "-", "none"}


class ImportError_(Exception):
    """Raised when the file is not a PMR workbook in the expected layout."""


@dataclass
class ImportResult:
    sheet: str = ""
    created: int = 0
    already_uploaded: int = 0
    dropdown_values_added: int = 0
    warnings: list = field(default_factory=list)


def _norm(value):
    return re.sub(r"\s+", " ", str(value or "")).strip().lower()


def parse_date(value):
    """Return a date, or None for blank / N/A. Raise ValueError if unreadable."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, (int, float)):
        if 1 <= value <= 80000:
            return from_excel(value).date()
        raise ValueError(f"not a valid date number: {value}")
    text = re.sub(r"\s+", " ", str(value)).strip()
    if text.lower() in NOT_APPLICABLE:
        return None
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text.replace(".", ""), fmt).date()
        except ValueError:
            continue
    raise ValueError(f"not a date: {text!r}")


def parse_money(value):
    if value is None:
        return None
    if isinstance(value, (int, float, Decimal)):
        return Decimal(str(value)).quantize(Decimal("0.01"))
    text = str(value).replace(",", "").replace("₱", "").replace("PHP", "").replace("Php", "").strip()
    if text.lower() in NOT_APPLICABLE:
        return None
    try:
        return Decimal(text).quantize(Decimal("0.01"))
    except InvalidOperation as exc:
        raise ValueError(f"not an amount: {str(value)[:40]!r}") from exc


def split_doc_date(value):
    """Split a cell like '<number> <date>' into (number, date)."""
    if value is None:
        return "", None
    if isinstance(value, (datetime, date)):
        return "", parse_date(value)
    text = re.sub(r"\s+", " ", str(value)).strip()
    if text.lower() in NOT_APPLICABLE:
        return "", None
    match = DATE_IN_TEXT.search(text)
    if match:
        try:
            found = parse_date(match.group(1))
            number = (text[: match.start()] + text[match.end():]).strip(" ,;-")
            return number, found
        except ValueError:
            pass
    return text, None


def _text(value):
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip()


def _fingerprint(values):
    canonical = json.dumps({k: str(v) for k, v in sorted(values.items())}, ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _find_header_row(ws):
    for row in range(1, min(ws.max_row, 20) + 1):
        if all(_norm(ws[f"{letter}{row}"].value).startswith(text) for letter, text in ANCHORS.items()):
            return row
    return None


def _pick_sheet(wb):
    names = [PREFERRED_SHEET] + [n for n in wb.sheetnames if n != PREFERRED_SHEET]
    for name in names:
        if name in wb.sheetnames:
            ws = wb[name]
            row = _find_header_row(ws)
            if row:
                return ws, row
    raise ImportError_(
        "Could not find the PMR layout. The sheet must have the headers 'PR Number' (D), "
        "'Procurement Project' (H), 'Mode of Procurement' (K) and 'Source of Funds' (AF)."
    )


def _resolve_list(wb, formula):
    """Values of a list-type data validation: a quoted list or a sheet range."""
    formula = (formula or "").strip()
    if formula.startswith('"'):
        return [v.strip() for v in formula.strip('"').split(",") if v.strip()]
    match = re.match(r"^(?:'([^']+)'|([^!]+))!(.+)$", formula.lstrip("="))
    if not match:
        return []
    sheet_name = match.group(1) or match.group(2)
    if sheet_name not in wb.sheetnames:
        return []
    ws = wb[sheet_name]
    ref = match.group(3).replace("$", "")
    if re.fullmatch(r"\d+:\d+", ref):  # whole rows
        first, last = map(int, ref.split(":"))
        cells = ws.iter_rows(min_row=first, max_row=min(last, ws.max_row), values_only=True)
    else:
        min_col, min_row, max_col, max_row = range_boundaries(ref)
        cells = ws.iter_rows(
            min_row=min_row or 1,
            max_row=min(max_row or ws.max_row, ws.max_row),
            min_col=min_col or 1,
            max_col=max_col or ws.max_column,
            values_only=True,
        )
    values = []
    for row in cells:
        for cell in row:
            text = re.sub(r"\s+", " ", str(cell)).strip() if cell is not None else ""
            if text and text not in values:
                values.append(text)
    return values


def _dropdowns_from_validations(wb, ws):
    lists = {name: [] for name in DROPDOWN_COLUMNS.values()}
    wanted = {column_index_from_string(letter): name for letter, name in DROPDOWN_COLUMNS.items()}
    for dv in ws.data_validations.dataValidation:
        if dv.type != "list":
            continue
        columns = set()
        for cell_range in dv.sqref.ranges:
            columns.update(range(cell_range.min_col, cell_range.max_col + 1))
        targets = {wanted[c] for c in columns if c in wanted}
        if not targets:
            continue
        values = _resolve_list(wb, dv.formula1)
        for name in targets:
            for value in values:
                if value not in lists[name]:
                    lists[name].append(value)
    return lists


def _add_dropdown_values(lists):
    added = 0
    for list_name, values in lists.items():
        start = DropdownOption.objects.filter(list_name=list_name).count()
        for offset, value in enumerate(values):
            value = value[:255]
            _, created = DropdownOption.objects.get_or_create(
                list_name=list_name, value=value, defaults={"sort_order": start + offset}
            )
            added += created
    return added


def import_workbook(file, load_dropdowns=True):
    try:
        wb = load_workbook(file, data_only=True)
    except Exception as exc:  # openpyxl raises many types for bad files
        raise ImportError_(f"Could not open the file as an Excel workbook ({exc.__class__.__name__}).") from exc

    ws, header_row = _pick_sheet(wb)
    result = ImportResult(sheet=ws.title)
    lists = _dropdowns_from_validations(wb, ws) if load_dropdowns else {}
    used_values = {name: [] for name in DROPDOWN_COLUMNS.values()}

    already_in_db = {}
    for fingerprint in Record.objects.exclude(import_fingerprint="").values_list("import_fingerprint", flat=True):
        already_in_db[fingerprint] = already_in_db.get(fingerprint, 0) + 1
    seen_in_file = {}

    with transaction.atomic():
        section = Record.Section.ONGOING
        for row in range(header_row + 1, ws.max_row + 1):
            row_text = " ".join(_norm(ws.cell(row, c).value) for c in range(1, 9))
            if "completed procurement activities" in row_text:
                section = Record.Section.COMPLETED
                continue
            if "ongoing procurement activities" in row_text or "on-going procurement activities" in row_text:
                section = Record.Section.ONGOING
                continue

            project = _text(ws[f"H{row}"].value)
            if not project or _norm(project) == "procurement project":
                continue  # blank, repeated header or totals row

            values, problems = {"section": section}, []
            for col in INTERNAL_COLUMNS:
                if col.kind in SKIP_KINDS:
                    continue
                raw = ws[f"{col.letter}{row}"].value
                name = "remarks" if col.field == "remarks_display" else col.field
                try:
                    if col.kind == "date":
                        values[name] = parse_date(raw)
                    elif col.kind == "money":
                        values[name] = parse_money(raw)
                    elif col.kind == "docdate":
                        values[f"{name}_no"], values[f"{name}_date"] = split_doc_date(raw)
                    else:
                        values[name] = _text(raw)
                except ValueError as exc:
                    problems.append(f"{col.letter} ({col.header.splitlines()[0]}): {exc}")
            if values.get("early_procurement") not in ("Yes", "No"):
                values["early_procurement"] = ""
            for field_name in ("pr_number", "aoc_number", "rfq_number", "purchase_order", "job_order", "contract_no"):
                values[field_name] = values.get(field_name, "")[:100]

            for letter, list_name in DROPDOWN_COLUMNS.items():
                col_field = next(c.field for c in INTERNAL_COLUMNS if c.letter == letter)
                value = values.get("remarks" if col_field == "remarks_display" else col_field, "")
                if value and value not in used_values[list_name]:
                    used_values[list_name].append(value)

            fingerprint = _fingerprint(values)
            seen_in_file[fingerprint] = seen_in_file.get(fingerprint, 0) + 1
            if seen_in_file[fingerprint] <= already_in_db.get(fingerprint, 0):
                result.already_uploaded += 1
                continue
            Record.objects.create(import_fingerprint=fingerprint, **values)
            result.created += 1
            for problem in problems:
                result.warnings.append(f"Row {row}: {problem}")

        if load_dropdowns:
            for name, values in used_values.items():
                lists.setdefault(name, [])
                lists[name] += [v for v in values if v not in lists[name]]
            result.dropdown_values_added = _add_dropdown_values(lists)

    return result
