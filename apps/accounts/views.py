from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _

from apps.core.ratelimit import client_ip, is_rate_limited

from .forms import LoginForm, RegisterForm


def _safe_next(request, fallback="core:home"):
    target = request.POST.get("next") or request.GET.get("next")
    if target and url_has_allowed_host_and_scheme(
        target, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return target
    return fallback


def register(request):
    if request.user.is_authenticated:
        return redirect("core:home")

    form = RegisterForm()
    if request.method == "POST":
        if is_rate_limited(f"register:{client_ip(request)}", limit=5, window_seconds=3600):
            messages.error(request, _("Too many attempts. Please try again later."))
            return redirect("accounts:register")
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            messages.success(request, _("Welcome, %(name)s! Your account has been created.") % {"name": user.username})
            return redirect(_safe_next(request))
    return render(request, "accounts/register.html", {"form": form, "next": _safe_next(request, "")})


class MarvaLoginView(LoginView):
    template_name = "accounts/login.html"
    form_class = LoginForm
    redirect_authenticated_user = True

    def post(self, request, *args, **kwargs):
        if is_rate_limited(f"login:{client_ip(request)}", limit=10, window_seconds=900):
            messages.error(request, _("Too many attempts. Please try again later."))
            return redirect("accounts:login")
        return super().post(request, *args, **kwargs)


class MarvaLogoutView(LogoutView):
    http_method_names = ["post", "options"]
