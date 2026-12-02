from django.contrib.sitemaps import Sitemap
from django.urls import reverse


class StaticViewSitemap(Sitemap):
    i18n = True
    changefreq = "daily"
    priority = 1.0

    def items(self):
        from .models import SiteSettings
        items = ["core:home", "catalog:list"]
        if SiteSettings.load().show_tour:
            items.append("tour:index")
        return items

    def location(self, item):
        return reverse(item)
