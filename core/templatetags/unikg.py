from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.utils.translation import get_language

from core.i18n import format_date, localized

register = template.Library()


def _lang():
    return (get_language() or "ru")[:2]


@register.simple_tag
def tri(obj, base):
    if obj is None:
        return ""
    return localized(obj, base, _lang())


@register.simple_tag
def trtext(obj, base):
    if obj is None:
        return ""
    return getattr(obj, f"{base}_ru", "") or ""


@register.simple_tag
def tdate(d):
    return format_date(d, _lang()) if d else ""


@register.simple_tag
def opt_obj(obj, current, attr="slug", base="name"):
    value = getattr(obj, attr)
    return format_html(
        '<option value="{}"{}>{}</option>',
        value,
        mark_safe(" selected") if str(value) == str(current) else "",
        localized(obj, base, _lang()),
    )


@register.simple_tag
def icon(name, extra=""):
    return format_html(
        '<svg class="ico {}" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="#i-{}"></use></svg>',
        extra, name,
    )


@register.filter
def get_item(d, key):
    try:
        return d.get(key)
    except AttributeError:
        return None


@register.filter
def intspace(value):
    try:
        return f"{int(value):,}".replace(",", " ")
    except (TypeError, ValueError):
        return value
