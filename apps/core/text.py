"""Matn yordamchilari: yangi o'zbek alifbosi va kirill harflari uchun slug."""
from django.utils.text import slugify

_TRANSLIT = {
    # Yangi o'zbek lotin alifbosi (2026)
    "ş": "sh", "ç": "ch", "ö": "o", "ğ": "g",
    # Eski yozuvdagi belgilar
    "ʻ": "", "ʼ": "", "‘": "", "’": "", "'": "", "`": "",
    # Kirill (rus va o'zbek)
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo",
    "ж": "j", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "x", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh", "ъ": "",
    "ы": "i", "ь": "", "э": "e", "ю": "yu", "я": "ya",
    "ў": "o", "қ": "q", "ғ": "g", "ҳ": "h",
}


def slugify_uz(text: str) -> str:
    text = (text or "").lower()
    text = "".join(_TRANSLIT.get(ch, ch) for ch in text)
    return slugify(text)[:180]


def unique_slug(instance, source: str, field: str = "slug") -> str:
    """Model uchun takrorlanmas slug yaratadi: kitob, kitob-2, kitob-3 ..."""
    base = slugify_uz(source) or "item"
    model = type(instance)
    slug, n = base, 2
    qs = model._default_manager.all()
    if instance.pk:
        qs = qs.exclude(pk=instance.pk)
    while qs.filter(**{field: slug}).exists():
        slug = f"{base}-{n}"
        n += 1
    return slug
