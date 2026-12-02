from django import template
from django.utils.http import urlencode

register = template.Library()

# Rasmsiz kitoblar uchun muqova ranglari (dizayndan)
COVER_COLORS = ["#4A2F1E", "#1F4D4C", "#5E2A2A", "#3F4527", "#2E3A55", "#5A3A1A"]


@register.filter
def cover_color(obj):
    pk = getattr(obj, "pk", None) or 0
    return COVER_COLORS[pk % len(COVER_COLORS)]


@register.filter
def tr(obj, field):
    """{{ obj|tr:"title" }} — joriy tildagi qiymat."""
    return obj.tr(field) if hasattr(obj, "tr") else ""


@register.simple_tag(takes_context=True)
def query_with(context, **kwargs):
    """Joriy GET parametrlarini saqlab, ba'zilarini almashtiradi: ?q=..&page=2"""
    request = context["request"]
    params = request.GET.copy()
    for key, value in kwargs.items():
        if value in (None, ""):
            params.pop(key, None)
        else:
            params[key] = value
    encoded = urlencode(sorted(params.items()), doseq=False) if params else ""
    return f"?{encoded}" if encoded else "?"
