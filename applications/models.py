import os

from django.contrib.auth.models import User
from django.db import models
from django.utils.translation import gettext_lazy as _

from accounts.notifications import notify_user

from .storage import get_private_storage

DOC_KINDS = [
    ("certificate", _("Аттестат об окончании школы")),
    ("passport", _("Паспорт")),
    ("photo", _("Фото 3×4")),
    ("ort", _("Сертификат ОРТ")),
    ("transcript", _("Академическая справка (табель оценок)")),
    ("medical", _("Медицинская справка")),
    ("nostr", _("Свидетельство о признании (нострификация)")),
    ("transl", _("Нотариальные переводы")),
]


def doc_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    return f"user_docs/{instance.user_id}/{instance.kind}{ext}"


class Application(models.Model):
    STATUS = [
        ("submitted", _("Подано")),
        ("docs_needed", _("Нужны документы")),
        ("review", _("На рассмотрении")),
        ("interview", _("Собеседование")),
        ("accepted", _("Принят")),
        ("rejected", _("Отказ")),
        ("withdrawn", _("Отозвано")),
    ]
    LEVEL = [("bachelor", _("Бакалавриат")), ("master", _("Магистратура")), ("college", _("Колледж (СПО)")), ("other", _("Другое"))]

    user = models.ForeignKey(User, related_name="applications", on_delete=models.CASCADE, verbose_name="Абитуриент")
    institution = models.ForeignKey("catalog.Institution", on_delete=models.CASCADE, verbose_name="Вуз / колледж")
    program = models.ForeignKey("catalog.Program", null=True, blank=True, on_delete=models.SET_NULL, verbose_name="Специальность")
    direction = models.ForeignKey("catalog.Direction", null=True, blank=True, on_delete=models.SET_NULL, verbose_name="Направление")
    level = models.CharField("Уровень", max_length=10, choices=LEVEL, default="bachelor")
    status = models.CharField("Статус", max_length=12, choices=STATUS, default="submitted")
    comment = models.TextField("Комментарий для абитуриента", blank=True)
    created = models.DateTimeField("Подано", auto_now_add=True)
    updated = models.DateTimeField("Обновлено", auto_now=True)

    class Meta:
        ordering = ["-created"]
        unique_together = [("user", "institution")]
        verbose_name = "Заявка"
        verbose_name_plural = "Заявки"

    def __str__(self):
        return f"{self.user.profile.full_name or self.user.get_username()} → {self.institution.abbr}"

    def save(self, *args, **kwargs):
        old = None
        if self.pk:
            old = Application.objects.filter(pk=self.pk).values_list("status", flat=True).first()
        super().save(*args, **kwargs)
        if old is not None and old != self.status:
            body = f"{self.institution.name_ru}: {self.get_status_display()}"
            if self.comment:
                body += f"\n\n{self.comment}"
            notify_user(self.user, "UniKG: статус вашей заявки изменился", body)

    @property
    def status_class(self):
        return {"accepted": "ok", "review": "ok", "interview": "ok", "docs_needed": "warn", "rejected": "warn"}.get(self.status, "")


class UserDocument(models.Model):
    user = models.ForeignKey(User, related_name="documents", on_delete=models.CASCADE, verbose_name="Абитуриент")
    kind = models.CharField("Вид документа", max_length=12, choices=DOC_KINDS)
    file = models.FileField("Файл", upload_to=doc_upload_path, storage=get_private_storage)
    original_name = models.CharField("Имя файла", max_length=255, blank=True)
    size = models.PositiveIntegerField("Размер, байт", default=0)
    quality_note = models.TextField("Замечания по качеству", blank=True)
    uploaded = models.DateTimeField("Загружено", auto_now=True)

    class Meta:
        unique_together = [("user", "kind")]
        verbose_name = "Документ"
        verbose_name_plural = "Документы абитуриентов"

    def __str__(self):
        return f"{self.get_kind_display()} — {self.user_id}"

    @property
    def warnings(self):
        return [l for l in self.quality_note.splitlines() if l.strip()]
