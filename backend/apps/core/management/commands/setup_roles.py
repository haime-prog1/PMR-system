from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

from apps.core.roles import ROLE_PERMISSIONS


class Command(BaseCommand):
    help = "Create or update the user-role groups and their permissions. Safe to run repeatedly."

    def handle(self, *args, **options):
        for role, apps in ROLE_PERMISSIONS.items():
            group, created = Group.objects.get_or_create(name=role)
            perms = []
            for app_label, models in apps.items():
                for model, actions in models.items():
                    for action in actions:
                        perms.append(
                            Permission.objects.get(
                                content_type__app_label=app_label,
                                codename=f"{action}_{model}",
                            )
                        )
            group.permissions.set(perms)
            verb = "Created" if created else "Updated"
            self.stdout.write(f"{verb} role '{role}' with {len(perms)} permissions")
        self.stdout.write(self.style.SUCCESS("Roles ready."))
