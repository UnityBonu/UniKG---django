from django.db import models
from django.utils.translation import gettext_lazy as _

from .i18n import TrMixin


class SiteSettings(models.Model):

    contact_email = models.EmailField("Email", blank=True, default="info@unikg.kg")
    contact_phone = models.CharField("Телефон", max_length=40, blank=True, default="+996 000 000 000")
    instagram = models.URLField("Instagram", blank=True)
    telegram = models.URLField("Telegram", blank=True)
    whatsapp = models.URLField("WhatsApp", blank=True)
    hero_image = models.ImageField("Фон главной страницы", upload_to="site/", blank=True)
    hero_dim = models.DecimalField("Затемнение фона (0–1)", max_digits=3, decimal_places=2, default=0.55)
    hero_blur = models.BooleanField("Матовое стекло под текстом", default=True)
    usd_rate = models.DecimalField(
        "Курс доллара (сом)", max_digits=7, decimal_places=2, default=87,
    )

    class Meta:
        verbose_name = "Настройки сайта"
        verbose_name_plural = "Настройки сайта"

    def __str__(self):
        return "Настройки сайта"

    @classmethod
    def load(cls):
        obj, created = cls.objects.get_or_create(pk=1)
        return obj

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)


class FAQ(TrMixin, models.Model):
    question_ru = models.CharField("Вопрос (RU)", max_length=300)
    question_ky = models.CharField("Вопрос (KG)", max_length=300, blank=True)
    question_en = models.CharField("Вопрос (EN)", max_length=300, blank=True)
    answer_ru = models.TextField("Ответ (RU)")
    answer_ky = models.TextField("Ответ (KG)", blank=True)
    answer_en = models.TextField("Ответ (EN)", blank=True)
    order = models.PositiveSmallIntegerField("Порядок", default=0)
    is_published = models.BooleanField("Показывать", default=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Частый вопрос"
        verbose_name_plural = "Частые вопросы"

    def __str__(self):
        return self.question_ru


class Grant(TrMixin, models.Model):
    title_ru = models.CharField("Название (RU)", max_length=200)
    title_ky = models.CharField("Название (KG)", max_length=200, blank=True)
    title_en = models.CharField("Название (EN)", max_length=200, blank=True)
    description_ru = models.TextField("Описание (RU)")
    description_ky = models.TextField("Описание (KG)", blank=True)
    description_en = models.TextField("Описание (EN)", blank=True)
    link = models.URLField("Ссылка", blank=True)
    order = models.PositiveSmallIntegerField("Порядок", default=0)
    is_published = models.BooleanField("Показывать", default=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Грант / стипендия"
        verbose_name_plural = "Гранты и стипендии"

    def __str__(self):
        return self.title_ru


class DocRequirement(TrMixin, models.Model):

    SCOPE = [("uni", "Для вузов (граждане КР / иностранцы)"), ("col", "Для колледжей (на базе 9 / 11 класса)")]
    STATUS = [
        ("req", _("Обязательно")),
        ("semi", _("Обычно требуется")),
        ("maybe", _("Возможно")),
        ("ask", _("Уточняйте у вуза")),
        ("none", "—"),
    ]

    scope = models.CharField("Таблица", max_length=3, choices=SCOPE, default="uni")
    name_ru = models.CharField("Документ (RU)", max_length=200)
    name_ky = models.CharField("Документ (KG)", max_length=200, blank=True)
    name_en = models.CharField("Документ (EN)", max_length=200, blank=True)
    desc_ru = models.CharField("Пояснение (RU)", max_length=300, blank=True)
    desc_ky = models.CharField("Пояснение (KG)", max_length=300, blank=True)
    desc_en = models.CharField("Пояснение (EN)", max_length=300, blank=True)
    status_a = models.CharField("Колонка 1 (граждане КР / база 9 кл.)", max_length=5, choices=STATUS, default="req")
    status_b = models.CharField("Колонка 2 (иностранцы / база 11 кл.)", max_length=5, choices=STATUS, default="req")
    order = models.PositiveSmallIntegerField("Порядок", default=0)

    class Meta:
        ordering = ["scope", "order", "id"]
        verbose_name = "Требуемый документ (таблица)"
        verbose_name_plural = "Таблица документов"

    def __str__(self):
        return f"[{self.scope}] {self.name_ru}"
