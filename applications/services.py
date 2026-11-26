import os
from datetime import date

from django.conf import settings
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from .models import DOC_KINDS, Application, UserDocument

DOC_TITLES = dict(DOC_KINDS)

DOC_HELP = {
    "certificate": _("Документ об окончании школы. Если ещё не выдан — загрузите справку или выписку оценок."),
    "passport": _("Скан или чёткое фото главной страницы. Должны быть видны все четыре угла."),
    "photo": _("Фото на светлом фоне."),
    "ort": _("Результат Общереспубликанского тестирования (электронный талон)."),
    "transcript": _("Перечень предметов и оценки по каждому."),
    "medical": _("Справка о состоянии здоровья (форма 086-У). Для иностранцев и медицинских направлений."),
    "nostr": _("Нужно, если документ об образовании получен за границей."),
    "transl": _("Переводы на русский или кыргызский, заверенные нотариусом."),
}


def required_docs(profile, institutions):
    keys = {"certificate", "passport", "photo"}
    foreign = profile.country != "KG"
    if not foreign:
        keys.add("ort")
    if foreign:
        keys.update({"transcript", "nostr", "transl"})
    if foreign or any(i.is_medical_like for i in institutions):
        keys.add("medical")
    return [k for k, label in DOC_KINDS if k in keys]


def missing_docs_for(user):
    apps = Application.objects.filter(user=user).select_related("institution")
    insts = [a.institution for a in apps]
    if not insts:
        return []
    have = set(UserDocument.objects.filter(user=user).values_list("kind", flat=True))
    return [k for k in required_docs(user.profile, insts) if k not in have]


ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}


def check_upload(uploaded):
    errors, warnings = [], []
    ext = os.path.splitext(uploaded.name)[1].lower()
    max_bytes = settings.MAX_DOC_SIZE_MB * 1024 * 1024
    if ext not in ALLOWED_EXT:
        errors.append(_("Допустимы только JPG, PNG, WEBP или PDF."))
        return errors, warnings
    if uploaded.size > max_bytes:
        errors.append(_("Файл слишком большой (максимум %(mb)s МБ).") % {"mb": settings.MAX_DOC_SIZE_MB})
        return errors, warnings
    if uploaded.size < 15 * 1024:
        warnings.append(_("Файл очень маленький — возможно, плохое качество."))
    if ext == ".pdf":
        return errors, warnings
    try:
        from PIL import Image, ImageFilter, ImageStat

        img = Image.open(uploaded)
        img.load()
        w, h = img.size
        if min(w, h) < 600:
            warnings.append(_("Низкое разрешение (%(w)s×%(h)s). Сфотографируйте ближе или сканируйте.") % {"w": w, "h": h})
        gray = img.convert("L")
        gray.thumbnail((1000, 1000))
        mean = ImageStat.Stat(gray).mean[0]
        if mean < 60:
            warnings.append(_("Слишком тёмное фото — добавьте света."))
        elif mean > 245:
            warnings.append(_("Слишком светлое / засвеченное фото."))
        lap = gray.filter(ImageFilter.Kernel((3, 3), [0, 1, 0, 1, -4, 1, 0, 1, 0], scale=1, offset=128))
        if ImageStat.Stat(lap).var[0] < 25:
            warnings.append(_("Фото выглядит размытым — переснимите, чтобы текст читался."))
        uploaded.seek(0)
    except Exception:
        errors.append(_("Не удалось открыть изображение. Загрузите другой файл."))
    return errors, warnings


def user_deadlines(user, include_general=True):
    from catalog.models import Deadline

    inst_ids = set(Application.objects.filter(user=user).values_list("institution_id", flat=True))
    inst_ids |= set(user.favorite_set.values_list("institution_id", flat=True))
    q = Q(institution_id__in=inst_ids)
    if include_general:
        q |= Q(institution__isnull=True)
    return (Deadline.objects.filter(q, is_published=True, date__gte=date.today())
            .select_related("institution").order_by("date"))


def _ics_escape(s):
    return (str(s).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n"))


def build_ics(deadlines, cal_name="UniKG"):
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//UniKG//Deadlines//RU", "CALSCALE:GREGORIAN",
             f"X-WR-CALNAME:{_ics_escape(cal_name)}"]
    for d in deadlines:
        who = f"{d.institution.abbr}: " if d.institution_id else ""
        lines += [
            "BEGIN:VEVENT",
            f"UID:unikg-deadline-{d.pk}@unikg",
            f"DTSTAMP:{date.today().strftime('%Y%m%d')}T000000Z",
            f"DTSTART;VALUE=DATE:{d.date.strftime('%Y%m%d')}",
            f"SUMMARY:{_ics_escape(who + d.title_ru)}",
            f"DESCRIPTION:{_ics_escape(d.url or '')}",
            "BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:UniKG", "TRIGGER:-P3D", "END:VALARM",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"
