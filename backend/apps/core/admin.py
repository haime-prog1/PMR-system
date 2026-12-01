from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from .models import (
    DocumentType,
    Employee,
    FundSource,
    InternalFund,
    PAPCode,
    ProcurementMode,
    RemarkOption,
    Stage,
    TWGCategory,
    Unit,
)

admin.site.site_header = "Digital PMR administration"
admin.site.site_title = "Digital PMR"


class ReferenceAdmin(SimpleHistoryAdmin):
    list_filter = ["is_active"]
    list_editable = ["is_active", "sort_order"]


@admin.register(Unit)
class UnitAdmin(ReferenceAdmin):
    list_display = ["code", "name", "is_active", "sort_order"]
    search_fields = ["code", "name"]


@admin.register(Employee)
class EmployeeAdmin(ReferenceAdmin):
    list_display = ["full_name", "unit", "email", "user", "is_active", "sort_order"]
    list_filter = ["is_active", "unit"]
    search_fields = ["full_name", "email"]
    autocomplete_fields = ["unit", "user"]


@admin.register(ProcurementMode)
class ProcurementModeAdmin(ReferenceAdmin):
    list_display = [
        "name",
        "legal_basis",
        "section",
        "requires_bidding_stages",
        "requires_rfq",
        "is_alternative",
        "equivalent",
        "is_active",
        "sort_order",
    ]
    list_filter = ["legal_basis", "is_active", "requires_bidding_stages"]
    search_fields = ["name", "section"]
    autocomplete_fields = ["equivalent"]


@admin.register(DocumentType)
class DocumentTypeAdmin(ReferenceAdmin):
    list_display = ["code", "name", "is_active", "sort_order"]
    search_fields = ["code", "name"]
    filter_horizontal = ["required_for_modes"]


@admin.register(PAPCode)
class PAPCodeAdmin(ReferenceAdmin):
    list_display = ["code", "description", "is_active", "sort_order"]
    search_fields = ["code", "description"]


@admin.register(RemarkOption)
class RemarkOptionAdmin(ReferenceAdmin):
    list_display = ["label", "implies_status", "allows_free_text", "is_active", "sort_order"]
    search_fields = ["label"]


for model in (TWGCategory, InternalFund, FundSource, Stage):

    @admin.register(model)
    class LabelAdmin(ReferenceAdmin):
        list_display = ["label", "is_active", "sort_order"]
        search_fields = ["label"]
