"""Google login restricted to the agency's Google Workspace domain(s)."""

from allauth.core.exceptions import ImmediateHttpResponse
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.conf import settings
from django.shortcuts import render


def email_domain_allowed(email, extra_data=None):
    """True only for a verified Google account whose e-mail domain and hosted
    domain ("hd") both match GOOGLE_ALLOWED_DOMAINS. Empty setting = nobody."""
    allowed = getattr(settings, "GOOGLE_ALLOWED_DOMAINS", [])
    if not allowed or not email or "@" not in email:
        return False
    extra_data = extra_data or {}
    domain = email.rsplit("@", 1)[1].lower()
    hosted_domain = str(extra_data.get("hd", "")).lower()
    verified = extra_data.get("email_verified", extra_data.get("verified_email", False))
    return domain in allowed and hosted_domain == domain and verified is True


class DomainRestrictedSocialAccountAdapter(DefaultSocialAccountAdapter):
    def _allowed(self, sociallogin):
        email = sociallogin.user.email or sociallogin.account.extra_data.get("email", "")
        return email_domain_allowed(email, sociallogin.account.extra_data)

    def pre_social_login(self, request, sociallogin):
        if not self._allowed(sociallogin):
            raise ImmediateHttpResponse(render(request, "pmr/login_denied.html", status=403))
        super().pre_social_login(request, sociallogin)

    def is_open_for_signup(self, request, sociallogin):
        return self._allowed(sociallogin)

    def save_user(self, request, sociallogin, form=None):
        # Staff status lets the user open the PMR screens. What they can see
        # or change depends on the group (Editor / Viewer) an admin assigns.
        user = super().save_user(request, sociallogin, form)
        user.is_staff = True
        user.save(update_fields=["is_staff"])
        return user
