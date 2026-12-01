import json
from io import StringIO
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.core.auth_adapter import email_domain_allowed
from apps.core.models import DocumentType, Employee, LegalBasis, ProcurementMode, RemarkOption, Unit
from apps.core.roles import ADMIN, ALL_ROLES, PROCUREMENT

SAMPLE = Path(settings.BASE_DIR) / "fixtures" / "sample_reference_lists.json"


@override_settings(GOOGLE_ALLOWED_DOMAINS=["agency.example"])
class DomainRestrictionTests(TestCase):
    def test_allows_verified_account_in_domain(self):
        self.assertTrue(email_domain_allowed("a@agency.example", {"hd": "agency.example", "email_verified": True}))

    def test_rejects_other_domain(self):
        self.assertFalse(email_domain_allowed("a@gmail.com", {"email_verified": True}))

    def test_rejects_personal_account_spoofing_domain_without_hd(self):
        self.assertFalse(email_domain_allowed("a@agency.example", {"email_verified": True}))

    def test_rejects_unverified(self):
        self.assertFalse(email_domain_allowed("a@agency.example", {"hd": "agency.example", "email_verified": False}))

    def test_rejects_lookalike_subdomain(self):
        self.assertFalse(
            email_domain_allowed("a@evil.agency.example", {"hd": "evil.agency.example", "email_verified": True})
        )

    @override_settings(GOOGLE_ALLOWED_DOMAINS=[])
    def test_fails_closed_without_configuration(self):
        self.assertFalse(email_domain_allowed("a@agency.example", {"hd": "agency.example", "email_verified": True}))


class RolesTests(TestCase):
    def test_setup_roles_is_idempotent(self):
        call_command("setup_roles", stdout=StringIO())
        call_command("setup_roles", stdout=StringIO())
        self.assertEqual(set(Group.objects.values_list("name", flat=True)), set(ALL_ROLES))
        admin = Group.objects.get(name=ADMIN)
        self.assertTrue(admin.permissions.filter(codename="change_procurementmode").exists())
        staff = Group.objects.get(name=PROCUREMENT)
        self.assertFalse(staff.permissions.filter(codename="change_procurementmode").exists())
        self.assertTrue(staff.permissions.filter(codename="view_procurementmode").exists())


class HomeViewTests(TestCase):
    def setUp(self):
        call_command("setup_roles", stdout=StringIO())
        self.user = get_user_model().objects.create_user("u", "u@agency.example", "x" * 16)

    def test_anonymous_redirected_to_login(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("account_login"), response["Location"])

    def test_user_without_role_sees_pending(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "Awaiting access", status_code=403)

    def test_user_with_role_sees_home(self):
        self.user.groups.add(Group.objects.get(name=PROCUREMENT))
        self.client.force_login(self.user)
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Welcome")

    def test_login_page_offers_google_only(self):
        response = self.client.get(reverse("account_login"))
        self.assertContains(response, "Sign in with Google")
        self.assertNotContains(response, 'type="password"')

    @override_settings(
        SOCIALACCOUNT_PROVIDERS={
            "google": {
                "APP": {"client_id": "dummy-client", "secret": "dummy"},
                "SCOPE": ["openid", "profile", "email"],
                "AUTH_PARAMS": {"hd": "agency.example"},
            }
        }
    )
    def test_google_button_redirects_to_google_with_domain_hint(self):
        from urllib.parse import parse_qs, urlparse

        response = self.client.post(reverse("google_login"))
        self.assertEqual(response.status_code, 302)
        target = urlparse(response["Location"])
        query = parse_qs(target.query)
        self.assertEqual(target.netloc, "accounts.google.com")
        self.assertEqual(query["hd"], ["agency.example"])
        self.assertTrue(query["redirect_uri"][0].endswith("/accounts/google/login/callback/"))

    def test_local_signup_disabled(self):
        response = self.client.get("/accounts/signup/")
        self.assertNotEqual(response.status_code, 200)

    def test_healthz(self):
        self.assertEqual(self.client.get("/healthz").content, b"ok")


class LoadReferenceListsTests(TestCase):
    def test_loads_sample_and_is_rerunnable(self):
        call_command("load_reference_lists", str(SAMPLE), stdout=StringIO())
        call_command("load_reference_lists", str(SAMPLE), stdout=StringIO())
        self.assertEqual(Unit.objects.count(), 2)
        self.assertEqual(Employee.objects.count(), 2)
        self.assertEqual(ProcurementMode.objects.count(), 4)

    def test_both_legal_bases_coexist_and_link(self):
        call_command("load_reference_lists", str(SAMPLE), stdout=StringIO())
        new = ProcurementMode.objects.get(name="Sample Small-Value Mode", legal_basis=LegalBasis.RA_12009)
        old = ProcurementMode.objects.get(name="Sample Small-Value Mode", legal_basis=LegalBasis.RA_9184)
        self.assertEqual(new.equivalent, old)
        self.assertTrue(new.requires_rfq)
        self.assertIn("RA 12009", str(new))

    def test_required_documents_and_remarks(self):
        call_command("load_reference_lists", str(SAMPLE), stdout=StringIO())
        self.assertEqual(DocumentType.objects.get(code="DOC1").required_for_modes.count(), 2)
        self.assertEqual(RemarkOption.objects.get(label="Sample remark: failed").implies_status, "FAILED")

    def test_dry_run_saves_nothing(self):
        call_command("load_reference_lists", str(SAMPLE), "--dry-run", stdout=StringIO())
        self.assertEqual(Unit.objects.count(), 0)

    def test_invalid_legal_basis_rolls_back(self):
        path = Path(self._tmp_file({"units": [{"code": "U1"}], "procurement_modes": [{"name": "M", "legal_basis": "XX"}]}))
        with self.assertRaises(CommandError):
            call_command("load_reference_lists", str(path), stdout=StringIO())
        self.assertEqual(Unit.objects.count(), 0)

    def test_unknown_unit_for_employee(self):
        path = self._tmp_file({"employees": [{"full_name": "A", "unit": "NOPE"}]})
        with self.assertRaises(CommandError):
            call_command("load_reference_lists", path, stdout=StringIO())

    def _tmp_file(self, payload):
        import tempfile

        handle = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        json.dump(payload, handle)
        handle.close()
        self.addCleanup(Path(handle.name).unlink)
        return handle.name


class InactiveEntriesTests(TestCase):
    def test_active_queryset_hides_inactive(self):
        Unit.objects.create(code="A")
        Unit.objects.create(code="B", is_active=False)
        self.assertEqual(list(Unit.objects.active().values_list("code", flat=True)), ["A"])
