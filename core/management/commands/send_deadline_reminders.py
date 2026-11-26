from datetime import date, timedelta

from django.core.management.base import BaseCommand

from accounts.models import Profile
from accounts.notifications import notify_user
from applications.services import user_deadlines


class Command(BaseCommand):
    help = "Напоминания о дедлайнах за 7, 3 и 1 день. Запускайте раз в день (cron / планировщик)."

    def add_arguments(self, parser):
        parser.add_argument("--days", default="7,3,1", help="За сколько дней напоминать, через запятую")

    def handle(self, *args, **opts):
        offsets = [int(x) for x in opts["days"].split(",") if x.strip()]
        targets = {date.today() + timedelta(days=n): n for n in offsets}
        sent = 0
        for profile in Profile.objects.select_related("user"):
            if not (profile.notify_email or profile.notify_telegram):
                continue
            items = [d for d in user_deadlines(profile.user) if d.date in targets]
            if not items:
                continue
            lines = []
            for d in items:
                who = f"{d.institution.abbr}: " if d.institution_id else ""
                lines.append(f"• {d.date:%d.%m.%Y} (через {targets[d.date]} дн.) — {who}{d.title_ru}")
            notify_user(profile.user, "UniKG: ближайшие сроки", "\n".join(lines))
            sent += 1
        self.stdout.write(self.style.SUCCESS(f"Отправлено уведомлений: {sent}"))
