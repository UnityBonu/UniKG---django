from django.contrib.auth.models import User
from django.db import models

from core.i18n import TrMixin


class CityLiving(models.Model):

    city = models.OneToOneField("catalog.City", on_delete=models.CASCADE, verbose_name="Город")
    rent_month = models.PositiveIntegerField("Аренда жилья, сом/мес", default=0)
    food_month = models.PositiveIntegerField("Питание, сом/мес", default=0)
    transport_month = models.PositiveIntegerField("Транспорт, сом/мес", default=0)
    other_month = models.PositiveIntegerField("Прочее, сом/мес", default=0)
    is_sample = models.BooleanField("Образец (замените реальными)", default=False)
    note = models.CharField("Примечание", max_length=200, blank=True)

    class Meta:
        verbose_name = "Расходы в городе"
        verbose_name_plural = "Расходы студента по городам"

    def __str__(self):
        return f"Расходы: {self.city}"


class CareerQuestion(TrMixin, models.Model):
    text_ru = models.CharField("Вопрос (RU)", max_length=300)
    text_ky = models.CharField("Вопрос (KG)", max_length=300, blank=True)
    text_en = models.CharField("Вопрос (EN)", max_length=300, blank=True)
    order = models.PositiveSmallIntegerField("Порядок", default=0)
    is_published = models.BooleanField("Показывать", default=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Вопрос профтеста"
        verbose_name_plural = "Профтест: вопросы"

    def __str__(self):
        return self.text_ru


class CareerOption(TrMixin, models.Model):
    question = models.ForeignKey(CareerQuestion, related_name="options", on_delete=models.CASCADE)
    text_ru = models.CharField("Вариант (RU)", max_length=300)
    text_ky = models.CharField("Вариант (KG)", max_length=300, blank=True)
    text_en = models.CharField("Вариант (EN)", max_length=300, blank=True)
    order = models.PositiveSmallIntegerField("Порядок", default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Вариант ответа"
        verbose_name_plural = "Варианты ответов"

    def __str__(self):
        return self.text_ru


class OptionWeight(models.Model):

    option = models.ForeignKey(CareerOption, related_name="weights", on_delete=models.CASCADE)
    direction = models.ForeignKey("catalog.Direction", on_delete=models.CASCADE, verbose_name="Направление")
    weight = models.SmallIntegerField("Баллы", default=2)

    class Meta:
        verbose_name = "Вес ответа"
        verbose_name_plural = "Веса ответа"

    def __str__(self):
        return f"{self.direction} +{self.weight}"


class PracticeQuestion(models.Model):
    LANG = [("ky", "Кыргызча"), ("ru", "Русский")]
    SUBJECT = [("math", "Математика"), ("analogy", "Аналогии"), ("reading", "Чтение и понимание"),
               ("grammar", "Грамматика"), ("other", "Другое")]

    lang = models.CharField("Язык вопроса", max_length=2, choices=LANG, default="ky")
    subject = models.CharField("Предмет", max_length=8, choices=SUBJECT, default="math")
    text = models.TextField("Вопрос")
    image = models.ImageField("Картинка (если нужна)", upload_to="practice/", blank=True)
    explanation = models.TextField("Объяснение ответа", blank=True)
    is_sample = models.BooleanField("Образец", default=False)
    is_published = models.BooleanField("Показывать", default=True)

    class Meta:
        verbose_name = "Вопрос ОРТ-тренажёра"
        verbose_name_plural = "ЖРТ тренажёр: вопросы"

    def __str__(self):
        return self.text[:70]


class PracticeChoice(models.Model):
    question = models.ForeignKey(PracticeQuestion, related_name="choices", on_delete=models.CASCADE)
    text = models.CharField("Вариант", max_length=300)
    is_correct = models.BooleanField("Правильный", default=False)

    class Meta:
        verbose_name = "Вариант"
        verbose_name_plural = "Варианты"

    def __str__(self):
        return self.text


class PracticeAttempt(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    question = models.ForeignKey(PracticeQuestion, on_delete=models.CASCADE)
    choice = models.ForeignKey(PracticeChoice, null=True, blank=True, on_delete=models.SET_NULL)
    is_correct = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created"]
        verbose_name = "Попытка"
        verbose_name_plural = "Попытки (тренажёр)"
