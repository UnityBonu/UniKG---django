from django.utils.translation import get_language

LANGS = ("ru", "ky", "en")

MONTHS = {
    "ru": ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"],
    "ky": ["январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август", "сентябрь", "октябрь", "ноябрь", "декабрь"],
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
}


def localized(obj, base, lang=None):
    lang = lang or (get_language() or "ru")[:2]
    value = getattr(obj, f"{base}_{lang}", "") or ""
    if not value:
        value = getattr(obj, f"{base}_ru", "") or getattr(obj, f"{base}_ky", "") or getattr(obj, f"{base}_en", "") or ""
    return value


class TrMixin:
    def tr(self, base, lang=None):
        return localized(self, base, lang)


def format_date(d, lang):
    if not d:
        return ""
    if lang == "ky":
        return f"{d.day}-{MONTHS['ky'][d.month - 1]}, {d.year}"
    return f"{d.day} {MONTHS.get(lang, MONTHS['ru'])[d.month - 1]} {d.year}"
