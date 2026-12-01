from django.apps import AppConfig
from django.db.models.signals import post_migrate

EDITOR = "Editor"
VIEWER = "Viewer"

ROLE_PERMISSIONS = {
    EDITOR: [f"{a}_{m}" for m in ("record", "attachment", "dropdownoption") for a in ("add", "change", "delete", "view")],
    VIEWER: ["view_record", "view_attachment", "view_dropdownoption"],
}


def create_roles(sender, **kwargs):
    from django.contrib.auth.models import Group, Permission

    for role, codenames in ROLE_PERMISSIONS.items():
        group, _ = Group.objects.get_or_create(name=role)
        group.permissions.set(Permission.objects.filter(content_type__app_label="pmr", codename__in=codenames))


def delete_attachment_file(sender, instance, **kwargs):
    if instance.file:
        instance.file.delete(save=False)


class PmrConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.pmr"
    label = "pmr"
    verbose_name = "PMR"

    def ready(self):
        from django.db.models.signals import post_delete

        from .models import Attachment

        post_migrate.connect(create_roles, sender=self)
        post_delete.connect(delete_attachment_file, sender=Attachment)
