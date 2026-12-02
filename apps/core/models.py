import html
import re

from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _

from .translation import TranslatedMixin


def _clean_handle(value: str) -> str:
    """'@marva_kitoblar', 't.me/marva' yoki to'liq havoladan faqat nomni ajratadi."""
    value = (value or "").strip()
    for prefix in (
        "https://", "http://", "www.", "t.me/", "telegram.me/", "instagram.com/",
    ):
        if value.lower().startswith(prefix):
            value = value[len(prefix):]
    return value.strip("/").lstrip("@").split("?")[0]


MAP_EMBED_PREFIXES = (
    "https://www.google.com/maps/embed",
    "https://maps.google.com/maps?",
    "https://yandex.uz/map-widget/",
    "https://yandex.ru/map-widget/",
    "https://yandex.com/map-widget/",
)


def extract_map_src(value: str) -> str:
    """Google/Yandex bergan <iframe ...> kodidan faqat src havolasini ajratib oladi."""
    value = (value or "").strip()
    if "<iframe" in value.lower():
        match = re.search(r"""src\s*=\s*["']([^"']+)["']""", value, re.IGNORECASE)
        value = html.unescape(match.group(1)).strip() if match else ""
    return value


def is_embeddable_map(url: str) -> bool:
    if not url.startswith(MAP_EMBED_PREFIXES):
        return False
    if url.startswith("https://maps.google.com/maps?"):
        return "output=embed" in url
    return True


class ContactLinksMixin(models.Model):
    """Telegram, Instagram va telefon havolalari (sayt va xodimlar uchun)."""

    telegram = models.CharField(
        _("Telegram"), max_length=64, blank=True, help_text=_("Username without @, e.g. marva_kitoblar")
    )
    instagram = models.CharField(
        _("Instagram"), max_length=64, blank=True, help_text=_("Username without @, e.g. marva_kitoblar")
    )
    phone = models.CharField(_("Phone"), max_length=32, blank=True, help_text="+998 90 123 45 67")

    class Meta:
        abstract = True

    def clean(self):
        super().clean()
        self.telegram = _clean_handle(self.telegram)
        self.instagram = _clean_handle(self.instagram)
        digits = "".join(ch for ch in self.phone if ch.isdigit())
        if self.phone and not 7 <= len(digits) <= 15:
            raise ValidationError({"phone": _("Enter a valid phone number.")})

    @property
    def telegram_url(self) -> str:
        return f"https://t.me/{self.telegram}" if self.telegram else ""

    @property
    def instagram_url(self) -> str:
        return f"https://instagram.com/{self.instagram}" if self.instagram else ""

    @property
    def phone_url(self) -> str:
        if not self.phone:
            return ""
        digits = "".join(ch for ch in self.phone if ch.isdigit())
        return f"tel:+{digits}" if self.phone.strip().startswith("+") else f"tel:{digits}"


class SiteSettings(TranslatedMixin, ContactLinksMixin):
    """Saytning umumiy ma'lumotlari. Bazada faqat bitta yozuv bo'ladi."""

    tagline_uz = models.CharField(_("Tagline (Uzbek)"), max_length=120, default="Kitob — eng yaxşi döst")
    tagline_en = models.CharField(_("Tagline (English)"), max_length=120, blank=True, default="A book is the best friend")
    tagline_ru = models.CharField(_("Tagline (Russian)"), max_length=120, blank=True, default="Книга — лучший друг")

    address_uz = models.CharField(_("Address (Uzbek)"), max_length=255, blank=True)
    address_en = models.CharField(_("Address (English)"), max_length=255, blank=True)
    address_ru = models.CharField(_("Address (Russian)"), max_length=255, blank=True)

    working_hours_uz = models.CharField(_("Working hours (Uzbek)"), max_length=120, blank=True)
    working_hours_en = models.CharField(_("Working hours (English)"), max_length=120, blank=True)
    working_hours_ru = models.CharField(_("Working hours (Russian)"), max_length=120, blank=True)

    show_tour = models.BooleanField(
        _("Show 3D tour on site"),
        default=True,
        help_text=_("Untick to hide the 3D tour page, menu item and home page block."),
    )

    map_embed_url = models.URLField(
        _("Map embed link"),
        max_length=1000,
        blank=True,
        help_text=_("In Google Maps: Share → Embed a map → Copy HTML, then paste it here. Leave empty to hide the map."),
    )

    class Meta:
        verbose_name = _("Site settings")
        verbose_name_plural = _("Site settings")

    def __str__(self):
        return str(_("Site settings"))

    def clean(self):
        super().clean()
        self.map_embed_url = extract_map_src(self.map_embed_url)
        if self.map_embed_url and not is_embeddable_map(self.map_embed_url):
            raise ValidationError({"map_embed_url": _(
                "This is a regular map link. In Google Maps open Share → Embed a map and copy the HTML code."
            )})

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):  # yagona yozuv o'chirilmaydi
        return (0, {})

    @classmethod
    def load(cls) -> "SiteSettings":
        obj, _created = cls.objects.get_or_create(pk=1)
        return obj
