from django.contrib import admin
from django.db.models import Count
from django.http import HttpResponse
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html

from .exporter import build_workbook
from .forms import RecordForm
from .models import Attachment, DropdownOption, Record

admin.site.site_header = "Digital PMR"
admin.site.site_title = "Digital PMR"
admin.site.index_title = "Procurement Monitoring Report"


class AttachmentInline(admin.TabularInline):
    model = Attachment
    extra = 1
    fields = ["description", "file", "download", "uploaded_at", "uploaded_by"]
    readonly_fields = ["download", "uploaded_at", "uploaded_by"]

    @admin.display(description="Open")
    def download(self, obj):
        if not obj.pk:
            return ""
        return format_html('<a href="{}">{}</a>', reverse("attachment_download", args=[obj.pk]), obj.filename)


def _money(value):
    return "" if value is None else f"{value:,.2f}"


DAYS_LABELS = {
    "days_preproc_to_ib": "Days Pre-Proc to IB (i.3)",
    "days_ib_to_opening": "Days IB to Opening (i.4)",
    "days_opening_to_postqual": "Days Opening to Post-Qual",
    "days_opening_to_bacreso": "Days Opening to BAC Reso (i.5)",
    "days_ib_to_bacreso": "Days IB to BAC Reso (i.6)",
    "days_noa_to_ntp": "Days NOA to NTP (i.7)",
    "days_ib_to_ntp": "Days IB to NTP (i.8)",
}


def _days_display(field, label):
    def show(self, obj):
        value = getattr(obj, field)
        return "" if value is None else value

    show.short_description = label
    show.__name__ = f"{field}_display"
    return show


@admin.register(Record)
class RecordAdmin(admin.ModelAdmin):
    form = RecordForm
    inlines = [AttachmentInline]
    list_display = [
        "pr_number",
        "project_short",
        "pmo_end_user",
        "mode",
        "section",
        "abc",
        "contract",
        "stage",
        "files",
    ]
    list_display_links = ["pr_number", "project_short"]
    list_filter = ["section", "pmo_end_user", "mode", "twg", "fund_internal", "early_procurement", "remarks"]
    search_fields = [
        "pr_number", "rfq_number", "aoc_number", "project", "end_user",
        "supplier_1", "supplier_2", "supplier_3", "supplier_4",
        "purchase_order", "job_order", "contract_no",
    ]
    list_per_page = 50
    save_on_top = True
    actions = ["export_selected"]
    readonly_fields = [
        "days_preproc_to_ib_display", "days_ib_to_opening_display", "days_opening_to_postqual_display", "days_opening_to_bacreso_display",
        "days_ib_to_bacreso_display", "days_noa_to_ntp_display", "days_ib_to_ntp_display",
        "abc_total_display", "contract_total_display", "variance_display", "stage", "failed",
    ]
    fieldsets = [
        ("Procurement", {"fields": [
            "section",
            ("pr_number", "rfq_number", "aoc_number", "pap_code"),
            "project",
            ("end_user", "pmo_end_user"),
            ("fund_internal", "twg"),
            ("mode", "early_procurement"),
            "evaluation_date",
        ]}),
        ("Actual procurement activities", {"fields": [
            ("pre_proc", "ib_posting", "days_preproc_to_ib_display"),
            ("prebid", "eligibility_check"),
            ("bid_opening", "days_ib_to_opening_display"),
            ("bid_evaluation", "post_qual", "days_opening_to_postqual_display"),
            ("bac_resolution", "days_opening_to_bacreso_display", "days_ib_to_bacreso_display"),
            ("noa", "contract_signing", "ntp"),
            ("days_noa_to_ntp_display", "days_ib_to_ntp_display"),
            ("delivery", "inspection_acceptance"),
        ]}),
        ("ABC and contract cost (PhP)", {"fields": [
            "source_of_funds",
            ("abc_mooe", "abc_co", "abc_total_display"),
            ("contract_mooe", "contract_co", "contract_total_display"),
            "variance_display",
        ]}),
        ("Observers – date of receipt of invitation", {"classes": ["collapse"], "fields": [
            "observers",
            ("obs_prebid", "obs_eligibility", "obs_opening"),
            ("obs_evaluation", "obs_post_qual", "obs_delivery"),
        ]}),
        ("Remarks", {"fields": [("remarks", "stage", "failed"), "remarks_details"]}),
        ("Suppliers", {"fields": [
            ("supplier_1", "supplier_2"), ("supplier_3", "supplier_4"),
            ("supplier_5", "supplier_6"), ("supplier_7", "supplier_8"),
        ]}),
        ("Recommendation and documents", {"fields": [
            ("twg_recommendation", "bac_recommendation"),
            ("purchase_order", "job_order", "contract_no", "po_jo_contract_date"),
            ("ors_burs_no", "ors_burs_date"),
            ("dv_no", "dv_date"),
            ("inspection_report_no", "inspection_report_date"),
            "ics_par",
        ]}),
    ]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_files=Count("attachments"))

    @admin.display(description="Procurement Project", ordering="project")
    def project_short(self, obj):
        return obj.project if len(obj.project) <= 70 else obj.project[:67] + "…"

    @admin.display(description="ABC")
    def abc(self, obj):
        return _money(obj.abc_total)

    @admin.display(description="Contract")
    def contract(self, obj):
        return _money(obj.contract_total)

    @admin.display(description="Files", ordering="_files")
    def files(self, obj):
        return obj._files or ""

    @admin.display(description="ABC total")
    def abc_total_display(self, obj):
        return _money(obj.abc_total)

    @admin.display(description="Contract total")
    def contract_total_display(self, obj):
        return _money(obj.contract_total)

    @admin.display(description="% Variance")
    def variance_display(self, obj):
        return "" if obj.variance is None else f"{obj.variance:.2%}"

    @admin.action(description="Export selected to Excel (PMR layout)", permissions=["view"])
    def export_selected(self, request, queryset):
        today = timezone.localdate()
        response = HttpResponse(
            build_workbook(queryset, today),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = f'attachment; filename="PMR_{today:%Y-%m-%d}.xlsx"'
        return response

    def save_formset(self, request, form, formset, change):
        for obj in formset.save(commit=False):
            if isinstance(obj, Attachment) and not obj.uploaded_by_id:
                obj.uploaded_by = request.user
            obj.save()
        for obj in formset.deleted_objects:
            obj.delete()
        formset.save_m2m()


for _field, _label in DAYS_LABELS.items():
    setattr(RecordAdmin, f"{_field}_display", _days_display(_field, _label))


@admin.register(DropdownOption)
class DropdownOptionAdmin(admin.ModelAdmin):
    list_display = ["value", "list_name", "sort_order"]
    list_editable = ["sort_order"]
    list_filter = ["list_name"]
    search_fields = ["value"]
