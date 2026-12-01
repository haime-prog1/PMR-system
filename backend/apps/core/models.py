"""Reference lists (dropdown sources) for the Digital PMR.

Every list here is maintained by an Admin through the Django admin or loaded
from an external file with ``manage.py load_reference_lists``. No list values
are stored in the repository.
"""

from django.conf import settings
from django.db import models
from simple_history.models import HistoricalRecords


class ActiveQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)


class ReferenceList(models.Model):
    """Common fields for admin-maintained dropdown lists."""

    is_active = models.BooleanField(
        default=True,
        help_text="Inactive entries stay on old records but are hidden from dropdowns.",
    )
    sort_order = models.PositiveIntegerField(default=0)

    objects = ActiveQuerySet.as_manager()

    class Meta:
        abstract = True
        ordering = ["sort_order", "pk"]


class Unit(ReferenceList):
    """PMO / end-user organisational unit."""

    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=200, blank=True)
    history = HistoricalRecords()

    class Meta(ReferenceList.Meta):
        ordering = ["sort_order", "code"]

    def __str__(self):
        return self.code


class Employee(ReferenceList):
    """End-user / implementing officer. Optionally linked to a login account."""

    full_name = models.CharField(max_length=200)
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name="employees", null=True, blank=True)
    email = models.EmailField(blank=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employee",
    )
    history = HistoricalRecords()

    class Meta(ReferenceList.Meta):
        ordering = ["full_name"]
        constraints = [
            models.UniqueConstraint(fields=["full_name", "unit"], name="uniq_employee_name_unit"),
        ]

    def __str__(self):
        return self.full_name


class LegalBasis(models.TextChoices):
    RA_9184 = "RA9184", "RA 9184 (2016 Revised IRR)"
    RA_12009 = "RA12009", "RA 12009 (NGPA) and its IRR"


class ProcurementMode(ReferenceList):
    """Mode of procurement.

    Modes under RA 9184 and RA 12009 (NGPA) are kept side by side. Each mode
    records its legal basis, and a mode may point to its counterpart under the
    other law so indicators can be reported across both.
    """

    name = models.CharField(max_length=255)
    legal_basis = models.CharField(max_length=10, choices=LegalBasis.choices)
    section = models.CharField(max_length=50, blank=True, help_text="Section reference, e.g. the IRR section number.")
    requires_bidding_stages = models.BooleanField(
        default=False,
        help_text="Show pre-bid, eligibility, opening, evaluation and post-qualification milestones.",
    )
    requires_rfq = models.BooleanField(default=False, help_text="Generate an RFQ number for this mode.")
    is_alternative = models.BooleanField(
        default=True, help_text="Counts as an alternative mode (not competitive bidding) in the indicators."
    )
    equivalent = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        help_text="Counterpart mode under the other law, for combined reporting.",
    )
    history = HistoricalRecords()

    class Meta(ReferenceList.Meta):
        constraints = [
            models.UniqueConstraint(fields=["name", "legal_basis"], name="uniq_mode_name_basis"),
        ]

    def __str__(self):
        return f"{self.name} [{self.get_legal_basis_display()}]"


class SimpleLabelList(ReferenceList):
    label = models.CharField(max_length=255, unique=True)

    class Meta(ReferenceList.Meta):
        abstract = True

    def __str__(self):
        return self.label


class TWGCategory(SimpleLabelList):
    history = HistoricalRecords()

    class Meta(SimpleLabelList.Meta):
        verbose_name = "TWG category"
        verbose_name_plural = "TWG categories"


class InternalFund(SimpleLabelList):
    """Internal funding source (e.g. the agency's own fund classifications)."""

    history = HistoricalRecords()


class FundSource(SimpleLabelList):
    """Source of funds as reported in the GPPB PMR."""

    history = HistoricalRecords()


class PAPCode(ReferenceList):
    code = models.CharField(max_length=100, unique=True)
    description = models.CharField(max_length=255, blank=True)
    history = HistoricalRecords()

    class Meta(ReferenceList.Meta):
        verbose_name = "PAP code"
        ordering = ["sort_order", "code"]

    def __str__(self):
        return f"{self.code} {self.description}".strip()


class ProcurementStatus(models.TextChoices):
    ONGOING = "ONGOING", "Ongoing"
    AWARDED = "AWARDED", "Awarded"
    COMPLETED = "COMPLETED", "Completed"
    FAILED = "FAILED", "Failed"
    CANCELLED = "CANCELLED", "Cancelled"


class RemarkOption(SimpleLabelList):
    implies_status = models.CharField(
        max_length=10,
        choices=ProcurementStatus.choices,
        blank=True,
        help_text="Status this remark sets on a record, if any.",
    )
    allows_free_text = models.BooleanField(default=False, help_text="Require the user to type details.")
    history = HistoricalRecords()


class Stage(SimpleLabelList):
    """Procurement stage, used for the failure-stage indicator."""

    history = HistoricalRecords()


class DocumentType(ReferenceList):
    code = models.CharField(max_length=30, unique=True, help_text="Short code used in file names.")
    name = models.CharField(max_length=200)
    required_for_modes = models.ManyToManyField(
        ProcurementMode,
        blank=True,
        related_name="required_document_types",
        help_text="Modes for which this document must be attached.",
    )
    history = HistoricalRecords()

    class Meta(ReferenceList.Meta):
        ordering = ["sort_order", "code"]

    def __str__(self):
        return f"{self.code} – {self.name}"
