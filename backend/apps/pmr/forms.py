from django import forms

from .models import DropdownOption, Record

# Record field -> dropdown list
DROPDOWN_FIELDS = {
    "end_user": DropdownOption.ListName.END_USER,
    "fund_internal": DropdownOption.ListName.FUND_INTERNAL,
    "twg": DropdownOption.ListName.TWG,
    "pmo_end_user": DropdownOption.ListName.PMO,
    "mode": DropdownOption.ListName.MODE,
    "source_of_funds": DropdownOption.ListName.SOURCE_OF_FUNDS,
    "remarks": DropdownOption.ListName.REMARKS,
}


class RecordForm(forms.ModelForm):
    class Meta:
        model = Record
        fields = "__all__"
        widgets = {
            "project": forms.Textarea(attrs={"rows": 2, "cols": 80}),
            "observers": forms.Textarea(attrs={"rows": 2}),
            "remarks_details": forms.Textarea(attrs={"rows": 2}),
            "twg_recommendation": forms.Textarea(attrs={"rows": 2}),
            "bac_recommendation": forms.Textarea(attrs={"rows": 2}),
            "ics_par": forms.Textarea(attrs={"rows": 2}),
            **{f"supplier_{i}": forms.Textarea(attrs={"rows": 3}) for i in range(1, 9)},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, list_name in DROPDOWN_FIELDS.items():
            if field_name not in self.fields:
                continue
            options = list(
                DropdownOption.objects.filter(list_name=list_name).values_list("value", flat=True)
            )
            current = getattr(self.instance, field_name, "")
            if current and current not in options:
                options.append(current)  # keep old values selectable
            model_field = self.fields[field_name]
            self.fields[field_name] = forms.ChoiceField(
                label=model_field.label,
                required=False,
                choices=[("", "---------")] + [(o, o) for o in options],
                help_text=model_field.help_text,
            )
        for name, field in self.fields.items():
            if isinstance(field, forms.DateField):
                field.widget = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")


class UploadForm(forms.Form):
    file = forms.FileField(help_text="Excel workbook (.xlsx) in the PMR Internal layout.")
    load_dropdowns = forms.BooleanField(
        required=False, initial=True, label="Also load the dropdown lists from the workbook"
    )

    def clean_file(self):
        file = self.cleaned_data["file"]
        if not file.name.lower().endswith((".xlsx", ".xlsm")):
            raise forms.ValidationError("Please upload an .xlsx file. In Google Sheets: File → Download → .xlsx.")
        return file


class ExportForm(forms.Form):
    as_of = forms.DateField(label="Report as of", widget=forms.DateInput(attrs={"type": "date"}))
