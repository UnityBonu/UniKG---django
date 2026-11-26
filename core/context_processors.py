from django.urls import reverse

from .models import SiteSettings


def site(request):
    try:
        settings_obj = SiteSettings.load()
    except Exception:
        settings_obj = None
    defs = [
        ("catalog:universities", "Вузы"),
        ("catalog:colleges", "Колледжи"),
        ("catalog:programs", "Специальности"),
        ("core:grants", "Гранты"),
        ("tools:hub", "Инструменты"),
        ("blog:list", "Блог"),
    ]
    nav = []
    for name, label in defs:
        url = reverse(name)
        nav.append({"url": url, "label": label, "active": request.path.startswith(url)})
    acting = getattr(request, "acting_user", None)
    is_agent_mode = bool(
        acting is not None
        and getattr(request.user, "is_authenticated", False)
        and acting.pk != request.user.pk
    )
    return {
        "site_settings": settings_obj,
        "nav_items": nav,
        "acting_user": acting,
        "acting_as_client": is_agent_mode,
    }
