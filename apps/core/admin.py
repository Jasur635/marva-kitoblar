from django import forms
from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import SiteSettings, extract_map_src


class SiteSettingsForm(forms.ModelForm):
    # Matn maydoni: Google bergan butun <iframe> kodini ham qabul qiladi
    map_embed_url = forms.CharField(
        label=_("Map embed link"),
        required=False,
        widget=forms.Textarea(attrs={"rows": 3, "style": "width: 100%"}),
        help_text=SiteSettings._meta.get_field("map_embed_url").help_text,
    )

    class Meta:
        model = SiteSettings
        fields = "__all__"

    def clean_map_embed_url(self):
        return extract_map_src(self.cleaned_data.get("map_embed_url", ""))


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    form = SiteSettingsForm
    fieldsets = (
        (_("Tagline"), {"fields": ("tagline_uz", "tagline_en", "tagline_ru")}),
        (_("3D tour"), {"fields": ("show_tour",)}),
        (_("Contacts"), {"fields": ("telegram", "instagram", "phone")}),
        (_("Address and working hours"), {
            "fields": (
                "address_uz", "address_en", "address_ru",
                "working_hours_uz", "working_hours_en", "working_hours_ru",
                "map_embed_url",
            )
        }),
    )

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
