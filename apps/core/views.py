from urllib.parse import urlsplit, urlunsplit

from django.conf import settings
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST

from apps.catalog.models import Category, Product
from apps.staff.models import StaffMember
from apps.tour.models import TourScene


def home(request):
    new_books = (
        Product.objects.published()
        .filter(kind=Product.Kind.BOOK)
        .with_comment_count()
        .select_related("category")[:8]
    )
    book_categories = (
        Category.objects.filter(
            is_active=True,
            products__kind=Product.Kind.BOOK,
            products__is_published=True,
        )
        .distinct()
        .order_by("order", "name_uz")[:8]
    )
    return render(request, "core/home.html", {
        "new_books": new_books,
        "book_categories": book_categories,
        "staff_members": StaffMember.objects.active(),
        "tour_preview": TourScene.objects.active().first() if _site_settings(request).show_tour else None,
    })


def _site_settings(request):
    from .context_processors import site
    return site(request)["site_settings"]


@require_GET
def robots_txt(request):
    lines = [
        "User-agent: *",
        f"Disallow: /{settings.ADMIN_URL}",
        "Disallow: /account/",
        f"Sitemap: {request.build_absolute_uri('/sitemap.xml')}",
    ]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain")


LANGUAGE_CODES = [code for code, _name in settings.LANGUAGES]


def _path_for_language(path: str, lang: str) -> str:
    """'/en/catalog/' + 'ru' -> '/ru/catalog/';  '/ru/' + 'uz' -> '/'  (o'zbekcha prefikssiz)."""
    for code in LANGUAGE_CODES:
        prefix = f"/{code}/"
        if path == f"/{code}" or path.startswith(prefix):
            path = "/" + path[len(prefix):]
            break
    if lang != settings.LANGUAGE_CODE:
        path = f"/{lang}{path}"
    return path


@require_POST
def switch_language(request):
    """Til almashtirish: joriy sahifaning o'zini tanlangan tilda ochadi.

    Django'ning standart set_language'i prefikssiz o'zbekcha manzillar bilan
    (/en/... dan boshqa tilga o'tishda) sahifani tarjima qila olmaydi.
    """
    lang = request.POST.get("language", "")
    if lang not in LANGUAGE_CODES:
        lang = settings.LANGUAGE_CODE

    next_url = request.POST.get("next") or "/"
    if not url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        next_url = "/"
    parts = urlsplit(next_url)
    target = urlunsplit(("", "", _path_for_language(parts.path or "/", lang), parts.query, ""))

    response = HttpResponseRedirect(target)
    response.set_cookie(
        settings.LANGUAGE_COOKIE_NAME,
        lang,
        max_age=settings.LANGUAGE_COOKIE_AGE,
        path=settings.LANGUAGE_COOKIE_PATH,
        domain=settings.LANGUAGE_COOKIE_DOMAIN,
        secure=settings.LANGUAGE_COOKIE_SECURE,
        httponly=settings.LANGUAGE_COOKIE_HTTPONLY,
        samesite=settings.LANGUAGE_COOKIE_SAMESITE,
    )
    return response
