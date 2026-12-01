"""User roles, implemented as Django groups.

New Google sign-ins get no role. They see an "awaiting access" page until an
Admin assigns a role in the admin site.
"""

ADMIN = "Admin"
PROCUREMENT = "Procurement Staff"
BAC_TWG = "BAC / TWG"
END_USER = "End-User"
SUPPLY = "Supply / Property"
ACCOUNTING = "Budget / Accounting"
VIEWER = "Management / Viewer"

ALL_ROLES = [ADMIN, PROCUREMENT, BAC_TWG, END_USER, SUPPLY, ACCOUNTING, VIEWER]

REFERENCE_MODELS = [
    "unit",
    "employee",
    "procurementmode",
    "twgcategory",
    "internalfund",
    "fundsource",
    "papcode",
    "remarkoption",
    "stage",
    "documenttype",
]

# Permissions on the reference lists. Procurement-record permissions are
# added when those apps are built (Phase 1 onward).
ROLE_PERMISSIONS = {
    ADMIN: {"core": {m: ["add", "change", "delete", "view"] for m in REFERENCE_MODELS}},
    PROCUREMENT: {"core": {m: ["view"] for m in REFERENCE_MODELS}},
    BAC_TWG: {"core": {m: ["view"] for m in REFERENCE_MODELS}},
    END_USER: {"core": {}},
    SUPPLY: {"core": {m: ["view"] for m in REFERENCE_MODELS}},
    ACCOUNTING: {"core": {m: ["view"] for m in REFERENCE_MODELS}},
    VIEWER: {"core": {m: ["view"] for m in REFERENCE_MODELS}},
}


def user_roles(user):
    if not user.is_authenticated:
        return []
    return list(user.groups.filter(name__in=ALL_ROLES).values_list("name", flat=True))


def has_any_role(user):
    return user.is_authenticated and (user.is_superuser or bool(user_roles(user)))
