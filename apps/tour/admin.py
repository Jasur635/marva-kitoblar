from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .models import TourHotspot, TourScene


class TourHotspotInline(admin.StackedInline):
    model = TourHotspot
    fk_name = "scene"
    extra = 0
    fields = (
        ("kind", "target_scene", "category", "url"),
        ("label_uz", "label_en", "label_ru"),
        ("yaw", "pitch"),
    )
    verbose_name = _("Sign")
    verbose_name_plural = _("Signs on this panorama (arrows and links)")


@admin.register(TourScene)
class TourSceneAdmin(admin.ModelAdmin):
    list_display = ("preview", "title_uz", "orientation", "coverage", "sign_count", "order", "is_active", "view_link")
    list_display_links = ("preview", "title_uz")
    list_editable = ("order", "is_active")
    list_filter = ("is_active", "orientation")
    search_fields = ("title_uz", "title_en", "title_ru")
    readonly_fields = ("image_preview", "how_to")
    inlines = [TourHotspotInline]
    fieldsets = (
        (None, {"fields": ("title_uz", "title_en", "title_ru", "order", "is_active")}),
        (_("Panorama"), {"fields": ("image", "image_preview", "orientation", "coverage")}),
        (_("Starting view"), {"fields": ("initial_yaw", "initial_pitch", "how_to")}),
    )

    @admin.display(description=_("Panorama"))
    def preview(self, obj):
        if not obj.image:
            return "—"
        return format_html('<img src="{}" alt="" style="height:44px;max-width:160px;object-fit:cover;border-radius:4px">', obj.image.url)

    @admin.display(description=_("Preview"))
    def image_preview(self, obj):
        if not obj or not obj.image:
            return "—"
        return format_html('<img src="{}" alt="" style="max-width:100%;max-height:260px;border-radius:6px">', obj.image.url)

    @admin.display(description=_("Signs"))
    def sign_count(self, obj):
        return obj.hotspots.count()

    @admin.display(description=_("On site"))
    def view_link(self, obj):
        if not obj.pk:
            return "—"
        return format_html('<a href="{}?scene={}" target="_blank">{}</a>', reverse("tour:index"), obj.pk, _("Open"))

    @admin.display(description=_("How to get coordinates"))
    def how_to(self, obj):
        return _("Open this point on the site while logged in as admin and click (without dragging) on the place where the sign should be. The yaw and pitch numbers appear at the bottom and are copied automatically.")
