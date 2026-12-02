"""Uch tilli maydonlar uchun yordamchilar.

Har bir tarjima qilinadigan maydon modelda uchta ustun sifatida saqlanadi:
`title_uz`, `title_en`, `title_ru`. O'zbekcha majburiy, qolganlari ixtiyoriy.
Joriy tilda qiymat bo'lmasa, o'zbekchasi ko'rsatiladi.
"""
from django.conf import settings
from django.utils.translation import get_language

LANGUAGE_CODES = [code for code, _name in settings.LANGUAGES]
DEFAULT_LANGUAGE = settings.LANGUAGE_CODE


def current_language() -> str:
    lang = (get_language() or DEFAULT_LANGUAGE).split("-")[0]
    return lang if lang in LANGUAGE_CODES else DEFAULT_LANGUAGE


class TranslatedMixin:
    """`obj.tr("title")` — joriy tildagi qiymat, bo'lmasa o'zbekchasi."""

    def tr(self, field: str) -> str:
        value = getattr(self, f"{field}_{current_language()}", "") or ""
        if not value:
            value = getattr(self, f"{field}_{DEFAULT_LANGUAGE}", "") or ""
        return value
