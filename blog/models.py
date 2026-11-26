from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import get_language

from core.i18n import TrMixin


class Category(TrMixin, models.Model):
    slug = models.SlugField("Код", unique=True)
    name_ru = models.CharField("Название (RU)", max_length=100)
    name_ky = models.CharField("Название (KG)", max_length=100, blank=True)
    name_en = models.CharField("Название (EN)", max_length=100, blank=True)
    order = models.PositiveSmallIntegerField("Порядок", default=0)

    class Meta:
        ordering = ["order", "name_ru"]
        verbose_name = "Рубрика"
        verbose_name_plural = "Рубрики"

    def __str__(self):
        return self.name_ru


class Post(TrMixin, models.Model):
    slug = models.SlugField("Код (для адреса)", unique=True)
    category = models.ForeignKey(Category, verbose_name="Рубрика", null=True, blank=True, on_delete=models.SET_NULL)
    title_ru = models.CharField("Заголовок (RU)", max_length=300)
    title_ky = models.CharField("Заголовок (KG)", max_length=300, blank=True)
    title_en = models.CharField("Заголовок (EN)", max_length=300, blank=True)
    excerpt_ru = models.TextField("Кратко (RU)", blank=True)
    excerpt_ky = models.TextField("Кратко (KG)", blank=True)
    excerpt_en = models.TextField("Кратко (EN)", blank=True)
    body_ru = models.TextField("Текст (RU, HTML)")
    body_ky = models.TextField("Текст (KG, HTML)", blank=True)
    body_en = models.TextField("Текст (EN, HTML)", blank=True)
    cover = models.ImageField("Обложка", upload_to="blog/", blank=True)
    read_minutes = models.PositiveSmallIntegerField("Минут чтения", default=4)
    published_at = models.DateTimeField("Дата публикации", default=timezone.now)
    is_published = models.BooleanField("Опубликовано", default=True)

    class Meta:
        ordering = ["-published_at"]
        verbose_name = "Статья / новость"
        verbose_name_plural = "Статьи и новости"

    def __str__(self):
        return self.title_ru

    def get_absolute_url(self):
        return reverse("blog:detail", args=[self.slug])

    def body_for(self, lang=None):
        lang = lang or get_language() or "ru"
        text = getattr(self, "body_" + lang, "")
        if text and text.strip():
            return text, False
        return self.body_ru, lang != "ru"
