"""One Record = one row of the PMR workbook."""

import uuid
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from .columns import MILESTONES


class DropdownOption(models.Model):
    """One entry of a dropdown list, like the workbook's validation lists."""

    class ListName(models.TextChoices):
        END_USER = "END_USER", "End-User / Implementing"
        FUND_INTERNAL = "FUND_INTERNAL", "Funding Source Internal"
        TWG = "TWG", "Technical Working Group"
        PMO = "PMO", "PMO/End-User"
        MODE = "MODE", "Mode of Procurement"
        SOURCE_OF_FUNDS = "SOURCE_OF_FUNDS", "Source of Funds"
        REMARKS = "REMARKS", "Remarks"

    list_name = models.CharField(max_length=20, choices=ListName.choices)
    value = models.CharField(max_length=255)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["list_name", "sort_order", "value"]
        constraints = [models.UniqueConstraint(fields=["list_name", "value"], name="uniq_dropdown_value")]
        verbose_name = "dropdown option"

    def __str__(self):
        return self.value


def _days(start, end):
    if start and end:
        return (end - start).days
    return None


class Record(models.Model):
    class Section(models.TextChoices):
        COMPLETED = "COMPLETED", "Completed procurement activities"
        ONGOING = "ONGOING", "Ongoing procurement activities"

    YES_NO = [("Yes", "Yes"), ("No", "No")]

    section = models.CharField(max_length=10, choices=Section.choices, default=Section.ONGOING)

    # Identification (A–K)
    aoc_number = models.CharField("Abstract of Canvass No.", max_length=100, blank=True)
    evaluation_date = models.DateField(null=True, blank=True)
    end_user = models.CharField("End-User / Implementing", max_length=255, blank=True)
    pr_number = models.CharField("PR No.", max_length=100, blank=True, db_index=True)
    fund_internal = models.CharField("Funding Source Internal", max_length=100, blank=True)
    rfq_number = models.CharField("RFQ No.", max_length=100, blank=True)
    twg = models.CharField("Technical Working Group", max_length=255, blank=True)
    pap_code = models.CharField("Code (PAP)", max_length=100, blank=True)
    project = models.TextField("Procurement Project")
    pmo_end_user = models.CharField("PMO/End-User", max_length=100, blank=True)
    early_procurement = models.CharField(
        "Early Procurement Activity?", max_length=3, choices=YES_NO, blank=True
    )
    mode = models.CharField("Mode of Procurement", max_length=255, blank=True)

    # Actual procurement activities (L–AE)
    pre_proc = models.DateField("Pre-Proc Conference", null=True, blank=True)
    ib_posting = models.DateField("Ads/Post of IB", null=True, blank=True)
    prebid = models.DateField("Pre-bid Conf", null=True, blank=True)
    eligibility_check = models.DateField(null=True, blank=True)
    bid_opening = models.DateField("Sub/Open of Bids", null=True, blank=True)
    bid_evaluation = models.DateField(null=True, blank=True)
    post_qual = models.DateField("Post Qual", null=True, blank=True)
    bac_resolution = models.DateField("BAC Resolution Recommending Award", null=True, blank=True)
    noa = models.DateField("Notice of Award", null=True, blank=True)
    contract_signing = models.DateField(null=True, blank=True)
    ntp = models.DateField("Notice to Proceed", null=True, blank=True)
    delivery = models.DateField("Delivery/ Completion", null=True, blank=True)
    inspection_acceptance = models.DateField("Inspection & Acceptance", null=True, blank=True)

    # Funds (AF–AL)
    source_of_funds = models.CharField(max_length=255, blank=True)
    abc_mooe = models.DecimalField("ABC – MOOE", max_digits=15, decimal_places=2, null=True, blank=True)
    abc_co = models.DecimalField("ABC – CO", max_digits=15, decimal_places=2, null=True, blank=True)
    contract_mooe = models.DecimalField("Contract Cost – MOOE", max_digits=15, decimal_places=2, null=True, blank=True)
    contract_co = models.DecimalField("Contract Cost – CO", max_digits=15, decimal_places=2, null=True, blank=True)

    # Observers (AN–AT)
    observers = models.TextField("List of Invited Observers", blank=True)
    obs_prebid = models.DateField("Invitation received – Pre-bid", null=True, blank=True)
    obs_eligibility = models.DateField("Invitation received – Eligibility", null=True, blank=True)
    obs_opening = models.DateField("Invitation received – Opening of Bids", null=True, blank=True)
    obs_evaluation = models.DateField("Invitation received – Bid Evaluation", null=True, blank=True)
    obs_post_qual = models.DateField("Invitation received – Post Qual", null=True, blank=True)
    obs_delivery = models.DateField("Invitation received – Delivery/Acceptance", null=True, blank=True)

    # Remarks (AU)
    remarks = models.CharField(max_length=255, blank=True)
    remarks_details = models.TextField(blank=True, help_text="Extra details, e.g. for 'Others'.")

    # Suppliers (AX–BE)
    supplier_1 = models.TextField("Supplier A", blank=True)
    supplier_2 = models.TextField("Supplier B", blank=True)
    supplier_3 = models.TextField("Supplier C", blank=True)
    supplier_4 = models.TextField("Supplier D", blank=True)
    supplier_5 = models.TextField("Supplier E", blank=True)
    supplier_6 = models.TextField("Supplier F", blank=True)
    supplier_7 = models.TextField("Supplier G", blank=True)
    supplier_8 = models.TextField("Supplier H", blank=True)

    # Post-award (BF–BO)
    twg_recommendation = models.TextField("TWG Recommendation", blank=True)
    bac_recommendation = models.TextField("BAC Recommendation", blank=True)
    purchase_order = models.CharField(max_length=100, blank=True)
    job_order = models.CharField(max_length=100, blank=True)
    contract_no = models.CharField("Contract", max_length=100, blank=True)
    po_jo_contract_date = models.DateField("PO/JO/Contract Date", null=True, blank=True)
    ors_burs_no = models.CharField("ORS/BURS No.", max_length=100, blank=True)
    ors_burs_date = models.DateField("ORS/BURS Date", null=True, blank=True)
    dv_no = models.CharField("DV No.", max_length=100, blank=True)
    dv_date = models.DateField("DV Date", null=True, blank=True)
    inspection_report_no = models.CharField("Inspection Report No.", max_length=100, blank=True)
    inspection_report_date = models.DateField("Inspection Report Date", null=True, blank=True)
    ics_par = models.TextField("ICS/PAR", blank=True)

    # Set on records brought in by "Upload workbook", so re-uploading the
    # same file does not add the same rows twice.
    import_fingerprint = models.CharField(max_length=64, blank=True, db_index=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["section", "pr_number", "pk"]
        verbose_name = "PMR record"

    def __str__(self):
        return f"{self.pr_number or 'No PR'} – {self.project[:60]}"

    # Computed columns (same as the workbook formulas)
    @property
    def days_preproc_to_ib(self):
        return _days(self.pre_proc, self.ib_posting)

    @property
    def days_ib_to_opening(self):
        return _days(self.ib_posting, self.bid_opening)

    @property
    def days_opening_to_postqual(self):
        return _days(self.bid_opening, self.post_qual)

    @property
    def days_opening_to_bacreso(self):
        return _days(self.bid_opening, self.bac_resolution)

    @property
    def days_ib_to_bacreso(self):
        return _days(self.ib_posting, self.bac_resolution)

    @property
    def days_noa_to_ntp(self):
        return _days(self.noa, self.ntp)

    @property
    def days_ib_to_ntp(self):
        return _days(self.ib_posting, self.ntp)

    @property
    def abc_total(self):
        if self.abc_mooe is None and self.abc_co is None:
            return None
        return (self.abc_mooe or Decimal(0)) + (self.abc_co or Decimal(0))

    @property
    def contract_total(self):
        if self.contract_mooe is None and self.contract_co is None:
            return None
        return (self.contract_mooe or Decimal(0)) + (self.contract_co or Decimal(0))

    @property
    def variance(self):
        """(ABC − Contract) / ABC, as a fraction; None when either is missing or zero."""
        abc, contract = self.abc_total, self.contract_total
        if not abc or not contract:
            return None
        return (abc - contract) / abc

    @property
    def stage(self):
        """Furthest milestone reached, or 'Cancelled'."""
        if self.remarks.strip().lower() == "cancelled":
            return "Cancelled"
        reached = ""
        for field, label in MILESTONES:
            if getattr(self, field):
                reached = label
        return reached

    @property
    def failed(self):
        return "Failed" if self.remarks.strip().lower().startswith("failed") else ""

    @property
    def remarks_display(self):
        if self.remarks and self.remarks_details:
            return f"{self.remarks}: {self.remarks_details}"
        return self.remarks or self.remarks_details

    # "number + date" document cells
    def _docdate(self, prefix):
        number = getattr(self, f"{prefix}_no")
        date = getattr(self, f"{prefix}_date")
        return " ".join(p for p in [number, date.strftime("%m/%d/%Y") if date else ""] if p)

    @property
    def ors_burs(self):
        return self._docdate("ors_burs")

    @property
    def dv(self):
        return self._docdate("dv")

    @property
    def inspection_report(self):
        return self._docdate("inspection_report")


ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png", ".doc", ".docx", ".xls", ".xlsx"}


def attachment_path(instance, filename):
    return f"attachments/{instance.record_id}/{uuid.uuid4().hex[:8]}_{Path(filename).name}"


def validate_attachment(file):
    if Path(file.name).suffix.lower() not in ALLOWED_EXTENSIONS:
        raise ValidationError(f"Allowed file types: {', '.join(sorted(ALLOWED_EXTENSIONS))}")
    limit = settings.MAX_ATTACHMENT_MB * 1024 * 1024
    if file.size > limit:
        raise ValidationError(f"File is larger than {settings.MAX_ATTACHMENT_MB} MB.")


class Attachment(models.Model):
    record = models.ForeignKey(Record, on_delete=models.CASCADE, related_name="attachments")
    description = models.CharField(max_length=255, blank=True, help_text="e.g. PR, RFQ, Abstract, NOA, PO, IAR, DV")
    file = models.FileField(upload_to=attachment_path, validators=[validate_attachment])
    uploaded_at = models.DateTimeField(auto_now_add=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, editable=False)

    class Meta:
        ordering = ["uploaded_at"]

    def __str__(self):
        return self.description or Path(self.file.name).name

    @property
    def filename(self):
        return Path(self.file.name).name.split("_", 1)[-1]
