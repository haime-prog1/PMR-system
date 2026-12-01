"""Tests use a small SYNTHETIC workbook built in code. No real data."""

import datetime
import shutil
import tempfile
from decimal import Decimal
from io import BytesIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from openpyxl import Workbook, load_workbook
from openpyxl.worksheet.datavalidation import DataValidation

from apps.pmr.auth_adapter import email_domain_allowed
from apps.pmr.columns import GPPB_COLUMNS, INTERNAL_COLUMNS
from apps.pmr.exporter import build_workbook
from apps.pmr.importer import ImportError_, import_workbook, parse_date, split_doc_date
from apps.pmr.models import Attachment, DropdownOption, Record

HEADERS = {c.letter: c.header for c in INTERNAL_COLUMNS}


def make_workbook(rows, completed_rows=()):
    """Synthetic workbook in the PMR Internal layout (header row 5)."""
    wb = Workbook()
    ws = wb.active
    ws.title = "PMR Internal"
    for letter, header in HEADERS.items():
        ws[f"{letter}5"] = header
    lists = wb.create_sheet("Lists")
    for i, v in enumerate(["Sample Remark", "Failed under sample rule", "Cancelled"], start=2):
        lists[f"A{i}"] = v
    dv = DataValidation(type="list", formula1="'Lists'!$A$2:$A$4")
    dv.add("AU6:AU50")
    ws.add_data_validation(dv)
    dv2 = DataValidation(type="list", formula1='"UNIT-A,UNIT-B"')
    dv2.add("I6:I50")
    ws.add_data_validation(dv2)

    r = 6
    ws[f"F{r}"] = "COMPLETED PROCUREMENT ACTIVITIES"
    r += 1
    for values in completed_rows:
        for letter, value in values.items():
            ws[f"{letter}{r}"] = value
        r += 1
    ws[f"AF{r}"] = "Total Allotted Budget of Procurement Activities"
    r += 1
    ws[f"F{r}"] = "ONGOING PROCUREMENT ACTIVITIES"
    r += 1
    ws[f"H{r}"] = "Procurement Project"  # repeated header row, must be skipped
    r += 1
    for values in rows:
        for letter, value in values.items():
            ws[f"{letter}{r}"] = value
        r += 1
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


SAMPLE_ROW = {
    "A": "AOC-X-1",
    "B": datetime.datetime(2026, 1, 5),
    "D": "PR-X-1",
    "H": "Sample project one",
    "I": "UNIT-A",
    "J": "No",
    "K": "Sample Mode",
    "M": datetime.datetime(2026, 1, 10),
    "Q": "01/20/2026",
    "AH": 1000,
    "AI": "N/A",
    "AK": "900.50",
    "AU": "Failed under sample rule",
    "AX": "SUPPLIER ONE\nBID AMOUNT: 900.50\nCOMPLIANT",
    "BL": datetime.datetime(2026, 2, 1),
    "BN": "IR-001 March 31, 2026",
}


class ParsingTests(TestCase):
    def test_dates(self):
        self.assertEqual(parse_date("01/20/2026"), datetime.date(2026, 1, 20))
        self.assertEqual(parse_date("January 5, 2026"), datetime.date(2026, 1, 5))
        self.assertIsNone(parse_date("N/A"))
        with self.assertRaises(ValueError):
            parse_date("not a date")

    def test_split_number_and_date(self):
        self.assertEqual(split_doc_date("IR-001 March  31, 2026"), ("IR-001", datetime.date(2026, 3, 31)))
        self.assertEqual(split_doc_date("IR-002"), ("IR-002", None))
        self.assertEqual(split_doc_date(datetime.datetime(2026, 2, 1)), ("", datetime.date(2026, 2, 1)))


class ImportTests(TestCase):
    def test_imports_rows_sections_and_values(self):
        completed = dict(SAMPLE_ROW, D="PR-X-0", H="Completed sample")
        result = import_workbook(make_workbook([SAMPLE_ROW], [completed]))
        self.assertEqual(result.created, 2)
        rec = Record.objects.get(pr_number="PR-X-1")
        self.assertEqual(rec.section, Record.Section.ONGOING)
        self.assertEqual(Record.objects.get(pr_number="PR-X-0").section, Record.Section.COMPLETED)
        self.assertEqual(rec.bid_opening, datetime.date(2026, 1, 20))
        self.assertEqual(rec.abc_mooe, Decimal("1000.00"))
        self.assertIsNone(rec.abc_co)
        self.assertEqual(rec.ors_burs_date, datetime.date(2026, 2, 1))
        self.assertEqual((rec.inspection_report_no, rec.inspection_report_date), ("IR-001", datetime.date(2026, 3, 31)))
        self.assertEqual(rec.remarks, "Failed under sample rule")

    def test_computed_columns(self):
        import_workbook(make_workbook([SAMPLE_ROW]))
        rec = Record.objects.get()
        self.assertEqual(rec.days_ib_to_opening, 10)
        self.assertIsNone(rec.days_preproc_to_ib)
        self.assertEqual(rec.abc_total, Decimal("1000.00"))
        self.assertEqual(rec.contract_total, Decimal("900.50"))
        self.assertEqual(rec.variance, Decimal("0.0995"))
        self.assertEqual(rec.stage, "Opening of Bids")
        self.assertEqual(rec.failed, "Failed")

    def test_reupload_adds_nothing_but_keeps_identical_rows(self):
        file_rows = [SAMPLE_ROW, SAMPLE_ROW, dict(SAMPLE_ROW, H="Other line, same PR")]
        first = import_workbook(make_workbook(file_rows))
        self.assertEqual(first.created, 3)
        second = import_workbook(make_workbook(file_rows))
        self.assertEqual((second.created, second.already_uploaded), (0, 3))
        self.assertEqual(Record.objects.count(), 3)

    def test_loads_dropdowns_from_validation_and_used_values(self):
        result = import_workbook(make_workbook([SAMPLE_ROW]))
        remarks = list(DropdownOption.objects.filter(list_name="REMARKS").values_list("value", flat=True))
        self.assertEqual(remarks, ["Sample Remark", "Failed under sample rule", "Cancelled"])
        self.assertEqual(
            set(DropdownOption.objects.filter(list_name="PMO").values_list("value", flat=True)), {"UNIT-A", "UNIT-B"}
        )
        self.assertTrue(DropdownOption.objects.filter(list_name="MODE", value="Sample Mode").exists())
        self.assertGreater(result.dropdown_values_added, 0)

    def test_bad_cells_become_warnings(self):
        result = import_workbook(make_workbook([dict(SAMPLE_ROW, AI="SOME TEXT", L="sometime")]))
        self.assertEqual(result.created, 1)
        self.assertEqual(len(result.warnings), 2)

    def test_rejects_other_layouts(self):
        wb = Workbook()
        wb.active["A1"] = "Something else"
        buffer = BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        with self.assertRaises(ImportError_):
            import_workbook(buffer)


class ExportTests(TestCase):
    def test_layout_and_totals(self):
        import_workbook(make_workbook([SAMPLE_ROW], [dict(SAMPLE_ROW, D="PR-X-0")]))
        wb = load_workbook(BytesIO(build_workbook(Record.objects.all(), datetime.date(2026, 6, 30))))
        internal, gppb = wb["PMR Internal"], wb["PMR"]
        self.assertEqual(internal.max_column, len(INTERNAL_COLUMNS))
        self.assertEqual(gppb.max_column, len(GPPB_COLUMNS))
        self.assertIn("June 30, 2026", internal["A3"].value)
        self.assertEqual(internal["H5"].value, "Procurement Project")
        self.assertEqual(gppb["B5"].value, "Procurement Project")
        labels = {c.value: internal.cell(c.row, c.column + 1).value for row in internal["AF"] for c in [row] if c.value}
        self.assertEqual(labels["Total Allotted Budget of Procurement Activities"], 1000)
        self.assertEqual(labels["Total Savings (Total Allotted Budget - Total Contract Price)"], 99.5)
        self.assertEqual(labels["Total Allotted Budget of On-going Procurement Activities"], 1000)


@override_settings(GOOGLE_ALLOWED_DOMAINS=["agency.example"])
class DomainRestrictionTests(TestCase):
    def test_rules(self):
        ok = {"hd": "agency.example", "email_verified": True}
        self.assertTrue(email_domain_allowed("a@agency.example", ok))
        self.assertFalse(email_domain_allowed("a@gmail.com", {"email_verified": True}))
        self.assertFalse(email_domain_allowed("a@agency.example", {"email_verified": True}))
        self.assertFalse(email_domain_allowed("a@agency.example", {"hd": "agency.example", "email_verified": False}))

    @override_settings(GOOGLE_ALLOWED_DOMAINS=[])
    def test_fails_closed(self):
        self.assertFalse(email_domain_allowed("a@agency.example", {"hd": "agency.example", "email_verified": True}))


class ScreenTests(TestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.media, ignore_errors=True)
        User = get_user_model()
        self.editor = User.objects.create_user("ed", "ed@agency.example", "x" * 16, is_staff=True)
        self.editor.groups.add(Group.objects.get(name="Editor"))
        self.viewer = User.objects.create_user("vi", "vi@agency.example", "x" * 16, is_staff=True)
        self.viewer.groups.add(Group.objects.get(name="Viewer"))
        self.nobody = User.objects.create_user("no", "no@agency.example", "x" * 16, is_staff=True)

    def test_home(self):
        self.assertEqual(self.client.get("/").status_code, 302)
        self.client.force_login(self.nobody)
        self.assertContains(self.client.get("/"), "Awaiting access", status_code=403)
        self.client.force_login(self.viewer)
        self.assertRedirects(self.client.get("/"), reverse("admin:pmr_record_changelist"))

    def test_admin_login_goes_to_google(self):
        response = self.client.get("/admin/login/?next=/admin/")
        self.assertTrue(response["Location"].startswith(reverse("account_login")))
        self.assertContains(self.client.get(reverse("account_login")), "Sign in with Google")

    def test_upload_page(self):
        self.client.force_login(self.viewer)
        self.assertEqual(self.client.get(reverse("upload_workbook")).status_code, 403)
        self.client.force_login(self.editor)
        file = SimpleUploadedFile("pmr.xlsx", make_workbook([SAMPLE_ROW]).getvalue())
        response = self.client.post(reverse("upload_workbook"), {"file": file, "load_dropdowns": "on"})
        self.assertContains(response, "New records: 1")
        self.assertEqual(Record.objects.count(), 1)

    def test_export_page(self):
        self.client.force_login(self.viewer)
        response = self.client.get(reverse("export_workbook"), {"as_of": "2026-06-30"})
        self.assertEqual(response["Content-Type"].split(";")[0], "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    def test_record_form_and_attachment(self):
        DropdownOption.objects.create(list_name="MODE", value="Sample Mode")
        self.client.force_login(self.editor)
        with self.settings(MEDIA_ROOT=self.media):
            response = self.client.post(
                reverse("admin:pmr_record_add"),
                {
                    "section": "ONGOING",
                    "project": "Typed in project",
                    "mode": "Sample Mode",
                    "attachments-TOTAL_FORMS": "1",
                    "attachments-INITIAL_FORMS": "0",
                    "attachments-0-description": "PR",
                    "attachments-0-file": SimpleUploadedFile("pr.pdf", b"%PDF-1.4 sample", "application/pdf"),
                },
            )
            self.assertEqual(response.status_code, 302, getattr(response, "context", None) and response.context.get("errors"))
            attachment = Attachment.objects.get()
            self.assertEqual(attachment.uploaded_by, self.editor)
            download = reverse("attachment_download", args=[attachment.pk])
            self.assertEqual(self.client.get(download).status_code, 200)
            self.client.force_login(self.nobody)
            self.assertEqual(self.client.get(download).status_code, 403)
            self.client.force_login(self.editor)
            record = Record.objects.get()
            self.client.post(reverse("admin:pmr_record_delete", args=[record.pk]), {"post": "yes"})
            self.assertFalse(Attachment.objects.exists())

    def test_rejects_disallowed_file_type(self):
        self.client.force_login(self.editor)
        with self.settings(MEDIA_ROOT=self.media):
            self.client.post(
                reverse("admin:pmr_record_add"),
                {
                    "section": "ONGOING",
                    "project": "P",
                    "attachments-TOTAL_FORMS": "1",
                    "attachments-INITIAL_FORMS": "0",
                    "attachments-0-file": SimpleUploadedFile("run.exe", b"MZ"),
                },
            )
        self.assertFalse(Record.objects.exists())

    def test_viewer_cannot_edit(self):
        self.client.force_login(self.viewer)
        self.assertEqual(self.client.get(reverse("admin:pmr_record_add")).status_code, 403)
        self.assertEqual(self.client.get(reverse("admin:pmr_record_changelist")).status_code, 200)
