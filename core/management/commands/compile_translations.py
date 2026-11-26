from django.conf import settings
from django.core.management.base import BaseCommand

from core.mo import compile_all


class Command(BaseCommand):
    help = "Собирает locale/*/LC_MESSAGES/django.mo из django.po без утилиты msgfmt"

    def handle(self, *args, **options):
        for root in settings.LOCALE_PATHS:
            for lang, count in compile_all(root):
                self.stdout.write(self.style.SUCCESS(f"{lang}: {count}"))
