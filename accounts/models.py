import secrets
import uuid

from django.contrib.auth.models import User
from django.db import models
from django.utils.translation import gettext_lazy as _


def new_share_code():
    return secrets.token_hex(4).upper()


def new_calendar_token():
    return uuid.uuid4().hex


class Profile(models.Model):
    ROLE = [("student", _("Абитуриент")), ("agent", _("Агент / консультант")), ("parent", _("Родитель"))]
    COUNTRIES = [("KG", _("Кыргызстан")), ("KZ", _("Казахстан")), ("UZ", _("Узбекистан")), ("TJ", _("Таджикистан")),
                 ("RU", _("Россия")), ("OTHER", _("Другая страна"))]

    user = models.OneToOneField(User, related_name="profile", on_delete=models.CASCADE)
    role = models.CharField("Роль", max_length=10, choices=ROLE, default="student")
    full_name = models.CharField("Полное имя", max_length=150, blank=True)
    country = models.CharField("Страна", max_length=5, choices=COUNTRIES, default="KG")
    school = models.CharField("Школа", max_length=200, blank=True)
    phone = models.CharField("Телефон", max_length=40, blank=True)
    ort_score = models.PositiveSmallIntegerField("Балл ОРТ", null=True, blank=True)
    managed_by = models.ForeignKey(User, related_name="managed_profiles", null=True, blank=True,
                                   on_delete=models.SET_NULL, verbose_name="Ведёт агент")
    share_code = models.CharField("Код для родителей", max_length=8, unique=True, default=new_share_code)
    calendar_token = models.CharField(max_length=32, unique=True, default=new_calendar_token)
    notify_email = models.BooleanField("Напоминания на email", default=True)
    notify_telegram = models.BooleanField("Напоминания в Telegram", default=False)
    telegram_chat_id = models.CharField("Telegram chat id", max_length=30, blank=True)

    class Meta:
        verbose_name = "Профиль"
        verbose_name_plural = "Профили"

    def __str__(self):
        return self.full_name or self.user.get_username()

    @property
    def is_foreign(self):
        return self.country != "KG"

    @property
    def basics_done(self):
        return bool(self.full_name and self.school and self.country)


class Favorite(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    institution = models.ForeignKey("catalog.Institution", on_delete=models.CASCADE)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("user", "institution")]
        verbose_name = "Избранное"
        verbose_name_plural = "Избранное"

    def __str__(self):
        return f"{self.user_id} ♥ {self.institution_id}"


class ParentLink(models.Model):

    parent = models.ForeignKey(User, related_name="parent_links", on_delete=models.CASCADE)
    student = models.ForeignKey(User, related_name="student_links", on_delete=models.CASCADE)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("parent", "student")]
        verbose_name = "Связь родитель–ученик"
        verbose_name_plural = "Связи родитель–ученик"

    def __str__(self):
        return f"{self.parent_id} → {self.student_id}"
