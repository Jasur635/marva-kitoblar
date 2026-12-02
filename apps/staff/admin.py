from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .models import StaffMember


@admin.register(StaffMember)
class StaffMemberAdmin(admin.ModelAdmin):
    list_display = ("avatar", "full_name", "position_uz", "telegram", "instagram", "phone", "order", "is_active")
    list_display_links = ("avatar", "full_name")
    list_editable = ("order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("full_name", "position_uz", "telegram", "instagram", "phone")
    readonly_fields = ("photo_preview",)
    fieldsets = (
        (None, {"fields": ("full_name", "order", "is_active")}),
        (_("Position"), {"fields": ("position_uz", "position_en", "position_ru")}),
        (_("Contacts"), {"fields": ("telegram", "instagram", "phone")}),
        (_("Photo"), {
            "fields": ("photo", "photo_preview"),
            "description": _("A vertical portrait photo works best (for example 800×1000)."),
        }),
    )

    @admin.display(description=_("Photo"))
    def avatar(self, obj):
        if not obj.photo:
            return "—"
        return format_html(
            '<img src="{}" alt="" style="width:40px;height:40px;object-fit:cover;border-radius:50%">',
            obj.photo.url,
        )

    @admin.display(description=_("Preview"))
    def photo_preview(self, obj):
        if not obj or not obj.photo:
            return _("No photo uploaded yet.")
        return format_html(
            '<img src="{}" alt="" style="width:160px;height:200px;object-fit:cover;border-radius:80px 80px 4px 4px;border:1px solid #AD8F68">',
            obj.photo.url,
        )
