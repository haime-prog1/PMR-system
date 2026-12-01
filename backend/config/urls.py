from django.contrib import admin
from django.http import HttpResponse
from django.urls import include, path

from apps.pmr import views


def healthz(request):
    return HttpResponse("ok", content_type="text/plain")


urlpatterns = [
    path("", views.home, name="home"),
    path("accounts/", include("allauth.urls")),
    path("pmr/upload/", views.upload_workbook, name="upload_workbook"),
    path("pmr/export/", views.export_workbook, name="export_workbook"),
    path("pmr/attachments/<int:pk>/", views.attachment_download, name="attachment_download"),
    # Google sign-in replaces the admin password form. The break-glass
    # superuser can still use the password form at /admin/local-login/.
    path("admin/login/", views.admin_login_redirect),
    path("admin/local-login/", admin.site.login, name="local_login"),
    path("admin/", admin.site.urls),
    path("healthz", healthz, name="healthz"),
]
