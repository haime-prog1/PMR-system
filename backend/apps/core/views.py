from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .roles import has_any_role, user_roles


@login_required
def home(request):
    if not has_any_role(request.user):
        return render(request, "core/pending.html", status=403)
    return render(request, "core/home.html", {"roles": user_roles(request.user)})
