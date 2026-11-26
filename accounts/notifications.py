import json
import logging
import urllib.request

from django.conf import settings
from django.core.mail import send_mail

log = logging.getLogger(__name__)


def send_telegram(chat_id, text):
    token = getattr(settings, "TELEGRAM_BOT_TOKEN", "")
    if not token or not chat_id:
        return False
    try:
        data = json.dumps({"chat_id": chat_id, "text": text}).encode("utf-8")
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{token}/sendMessage", data=data,
            headers={"Content-Type": "application/json"},
        )
        urllib.request.urlopen(req, timeout=5).read()
        return True
    except Exception:
        log.exception("Telegram send failed")
        return False


def notify_user(user, subject, body):
    profile = getattr(user, "profile", None)
    used = []

    target = user
    if profile and profile.managed_by_id and not user.email:
        target = profile.managed_by
        profile = getattr(target, "profile", None)
    if target.email and (profile is None or profile.notify_email):
        try:
            send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [target.email], fail_silently=True)
            used.append("email")
        except Exception:
            log.exception("Email send failed")
    if profile and profile.notify_telegram and profile.telegram_chat_id:
        if send_telegram(profile.telegram_chat_id, f"{subject}\n\n{body}"):
            used.append("telegram")
    return used
