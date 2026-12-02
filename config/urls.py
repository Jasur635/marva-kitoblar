from django.conf import settings
from django.conf.urls.i18n import i18n_patterns
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from apps.catalog.sitemaps import CategorySitemap, ProductSitemap
from apps.core.sitemaps import StaticViewSitemap
from apps.core.views import robots_txt, switch_language

sitemaps = {
    "static": StaticViewSitemap,
    "categories": CategorySitemap,
    "products": ProductSitemap,
}

urlpatterns = [
    path("i18n/setlang/", switch_language, name="set_language"),
    path(settings.ADMIN_URL, admin.site.urls),
    path("robots.txt", robots_txt, name="robots_txt"),
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps}, name="django.contrib.sitemaps.views.sitemap"),
]

# O'zbekcha manzillar prefikssiz (/), boshqa tillar: /en/..., /ru/...
urlpatterns += i18n_patterns(
    path("", include("apps.core.urls")),
    path("catalog/", include("apps.catalog.urls")),
    path("account/", include("apps.accounts.urls")),
    path("tour/", include("apps.tour.urls")),
    prefix_default_language=False,
)

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

admin.site.site_header = "Marva Kitoblar"
admin.site.site_title = "Marva Kitoblar"
admin.site.index_title = settings.SITE_NAME
