from django.contrib import admin, messages
from django.contrib.auth.decorators import login_required, permission_required
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import urlencode

from .exporter import build_workbook
from .forms import ExportForm, UploadForm
from .importer import ImportError_, import_workbook
from .models import Attachment, Record


@login_required
def home(request):
    if not request.user.has_perm("pmr.view_record"):
        return render(request, "pmr/pending.html", status=403)
    return redirect("admin:pmr_record_changelist")


@login_required
@permission_required(["pmr.add_record", "pmr.change_record"], raise_exception=True)
def upload_workbook(request):
    result = None
    form = UploadForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        try:
            result = import_workbook(form.cleaned_data["file"], form.cleaned_data["load_dropdowns"])
            messages.success(
                request,
                f"Uploaded from sheet '{result.sheet}': {result.created} new records, "
                f"{result.already_uploaded} rows were already uploaded before.",
            )
        except ImportError_ as exc:
            form.add_error("file", str(exc))
    context = {**admin.site.each_context(request), "title": "Upload PMR workbook", "form": form, "result": result}
    return render(request, "pmr/upload.html", context)


@login_required
@permission_required("pmr.view_record", raise_exception=True)
def export_workbook(request):
    form = ExportForm(request.GET or None, initial={"as_of": timezone.localdate()})
    if request.GET and form.is_valid():
        as_of = form.cleaned_data["as_of"]
        response = HttpResponse(
            build_workbook(Record.objects.all(), as_of),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = f'attachment; filename="PMR_as_of_{as_of:%Y-%m-%d}.xlsx"'
        return response
    context = {**admin.site.each_context(request), "title": "Export PMR to Excel", "form": form}
    return render(request, "pmr/export.html", context)


@login_required
@permission_required("pmr.view_attachment", raise_exception=True)
def attachment_download(request, pk):
    attachment = get_object_or_404(Attachment, pk=pk)
    try:
        handle = attachment.file.open("rb")
    except FileNotFoundError as exc:
        raise Http404("File is missing on the server.") from exc
    return FileResponse(handle, as_attachment=False, filename=attachment.filename)


def admin_login_redirect(request):
    """Send people to Google sign-in instead of the admin password form."""
    target = reverse("account_login")
    next_url = request.GET.get("next")
    return redirect(f"{target}?{urlencode({'next': next_url})}" if next_url else target)
