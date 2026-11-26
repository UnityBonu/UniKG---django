from django.db import models
from django.utils.translation import gettext_lazy as _
from django.urls import reverse

from core.i18n import TrMixin


class City(TrMixin, models.Model):
    slug = models.SlugField("Код", unique=True)
    name_ru = models.CharField("Название (RU)", max_length=100)
    name_ky = models.CharField("Название (KG)", max_length=100, blank=True)
    name_en = models.CharField("Название (EN)", max_length=100, blank=True)
    order = models.PositiveSmallIntegerField("Порядок", default=0)

    class Meta:
        ordering = ["order", "name_ru"]
        verbose_name = "Город"
        verbose_name_plural = "Города"

    def __str__(self):
        return self.name_ru


class Language(models.Model):
    code = models.CharField("Код", max_length=5, unique=True)
    name = models.CharField("Название", max_length=50)
    short = models.CharField("Короткая метка", max_length=5)

    class Meta:
        ordering = ["code"]
        verbose_name = "Язык обучения"
        verbose_name_plural = "Языки обучения"

    def __str__(self):
        return self.name


class Direction(TrMixin, models.Model):

    slug = models.SlugField("Код", unique=True)
    name_ru = models.CharField("Название (RU)", max_length=100)
    name_ky = models.CharField("Название (KG)", max_length=100, blank=True)
    name_en = models.CharField("Название (EN)", max_length=100, blank=True)
    order = models.PositiveSmallIntegerField("Порядок", default=0)

    class Meta:
        ordering = ["order", "name_ru"]
        verbose_name = "Направление"
        verbose_name_plural = "Направления"

    def __str__(self):
        return self.name_ru


class Institution(TrMixin, models.Model):
    KIND = [("uni", _("Университет / вуз")), ("col", _("Колледж"))]
    TYPE = [("state", _("Государственный")), ("private", _("Частный"))]
    CURRENCY = [("KGS", "сом"), ("USD", "$")]

    kind = models.CharField("Тип учреждения", max_length=3, choices=KIND, default="uni")
    slug = models.SlugField("Код (для адреса)", unique=True)
    abbr = models.CharField("Аббревиатура", max_length=30)
    name_ru = models.CharField("Название (RU)", max_length=300)
    name_ky = models.CharField("Название (KG)", max_length=300, blank=True)
    name_en = models.CharField("Название (EN)", max_length=300, blank=True)
    city = models.ForeignKey(City, verbose_name="Город", null=True, blank=True, on_delete=models.SET_NULL)
    address = models.CharField("Адрес", max_length=300, blank=True)
    inst_type = models.CharField("Государственный / частный", max_length=8, choices=TYPE, blank=True)
    is_medical = models.BooleanField("Медицинский", default=False)
    is_international = models.BooleanField("Международный", default=False)
    languages = models.ManyToManyField(Language, verbose_name="Языки обучения", blank=True)
    directions = models.ManyToManyField(Direction, verbose_name="Направления", blank=True)
    founded = models.PositiveSmallIntegerField("Год основания", null=True, blank=True)

    note_ru = models.CharField("Короткое описание (RU)", max_length=300, blank=True)
    note_ky = models.CharField("Короткое описание (KG)", max_length=300, blank=True)
    note_en = models.CharField("Короткое описание (EN)", max_length=300, blank=True)
    about_ru = models.TextField("О вузе (RU)", blank=True)
    about_ky = models.TextField("О вузе (KG)", blank=True)
    about_en = models.TextField("О вузе (EN)", blank=True)
    study_terms = models.CharField("Сроки обучения (для колледжей)", max_length=300, blank=True)
    warning = models.TextField("Предупреждение (жёлтая плашка)", blank=True)

    price_min = models.PositiveIntegerField("Стоимость в год, от", null=True, blank=True)
    price_max = models.PositiveIntegerField("Стоимость в год, до", null=True, blank=True)
    currency = models.CharField("Валюта", max_length=3, choices=CURRENCY, default="KGS")
    has_dormitory = models.BooleanField("Есть общежитие", default=False)
    dorm_price_month = models.PositiveIntegerField("Общежитие, сом/месяц", null=True, blank=True)

    website = models.URLField("Сайт", blank=True)
    phone = models.CharField("Телефон", max_length=60, blank=True)
    email = models.EmailField("Email", blank=True)

    logo = models.ImageField("Логотип", upload_to="logos/", blank=True)
    cover = models.ImageField("Главное фото (карточка)", upload_to="covers/", blank=True)

    is_published = models.BooleanField("Показывать на сайте", default=True)
    order = models.PositiveSmallIntegerField("Порядок", default=0)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["order", "abbr"]
        verbose_name = "Вуз / колледж"
        verbose_name_plural = "Вузы и колледжи"

    def __str__(self):
        return f"{self.abbr} — {self.name_ru}"

    def get_absolute_url(self):
        name = "catalog:university" if self.kind == "uni" else "catalog:college"
        return reverse(name, args=[self.slug])

    @property
    def is_medical_like(self):
        return self.is_medical or self.directions.filter(slug="med").exists()

    def lang_codes(self):
        langs = list(self.languages.all())
        return " · ".join(l.short for l in langs) if langs else "—"

    def price_text(self):
        def fmt(n):
            return f"{n:,}".replace(",", " ")
        cur = "$" if self.currency == "USD" else "сом"
        if self.price_min and self.price_max:
            return f"{fmt(self.price_min)}–{fmt(self.price_max)} {cur}"
        if self.price_min:
            return f"от {fmt(self.price_min)} {cur}"
        return "—"

    def cover_image(self):
        if self.cover:
            return self.cover
        photos = list(self.photos.all())
        return photos[0].image if photos else None


class InstitutionPhoto(models.Model):
    institution = models.ForeignKey(Institution, related_name="photos", on_delete=models.CASCADE)
    image = models.ImageField("Фото", upload_to="photos/")
    caption = models.CharField("Подпись", max_length=200, blank=True)
    order = models.PositiveSmallIntegerField("Порядок", default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Фото"
        verbose_name_plural = "Фотографии"

    def __str__(self):
        return self.caption or f"Фото #{self.pk}"


class Achievement(TrMixin, models.Model):
    institution = models.ForeignKey(Institution, related_name="achievements", on_delete=models.CASCADE)
    text_ru = models.CharField("Текст (RU)", max_length=400)
    text_ky = models.CharField("Текст (KG)", max_length=400, blank=True)
    text_en = models.CharField("Текст (EN)", max_length=400, blank=True)
    order = models.PositiveSmallIntegerField("Порядок", default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Достижение"
        verbose_name_plural = "Достижения"

    def __str__(self):
        return self.text_ru[:60]


class Alumnus(TrMixin, models.Model):
    institution = models.ForeignKey(Institution, related_name="alumni", on_delete=models.CASCADE)
    name = models.CharField("Имя", max_length=150)
    description_ru = models.CharField("Описание (RU)", max_length=300, blank=True)
    description_ky = models.CharField("Описание (KG)", max_length=300, blank=True)
    description_en = models.CharField("Описание (EN)", max_length=300, blank=True)
    photo = models.ImageField("Фото", upload_to="alumni/", blank=True)
    order = models.PositiveSmallIntegerField("Порядок", default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Известный выпускник"
        verbose_name_plural = "Известные выпускники"

    def __str__(self):
        return self.name

    @property
    def initials(self):
        return "".join(w[0] for w in self.name.split()[:2])


class Faculty(TrMixin, models.Model):
    institution = models.ForeignKey(Institution, related_name="faculties", on_delete=models.CASCADE, verbose_name="Вуз / колледж")
    name_ru = models.CharField("Название (RU)", max_length=250)
    name_ky = models.CharField("Название (KG)", max_length=250, blank=True)
    name_en = models.CharField("Название (EN)", max_length=250, blank=True)
    description_ru = models.TextField("Описание (RU)", blank=True)
    description_ky = models.TextField("Описание (KG)", blank=True)
    description_en = models.TextField("Описание (EN)", blank=True)
    order = models.PositiveSmallIntegerField("Порядок", default=0)

    class Meta:
        ordering = ["institution", "order", "name_ru"]
        verbose_name = "Факультет"
        verbose_name_plural = "Факультеты"

    def __str__(self):
        return f"{self.institution.abbr}: {self.name_ru}"


class Program(TrMixin, models.Model):

    LEVEL = [("bachelor", _("Бакалавриат")), ("master", _("Магистратура")), ("college", _("Колледж (СПО)")), ("other", _("Другое"))]
    STUDY_LANG = [("", "—"), ("ru", _("Русский")), ("ky", _("Кыргызский")), ("en", _("Английский")), ("tr", _("Турецкий"))]

    faculty = models.ForeignKey(Faculty, related_name="programs", on_delete=models.CASCADE, verbose_name="Факультет")
    direction = models.ForeignKey(Direction, null=True, blank=True, on_delete=models.SET_NULL, verbose_name="Направление")
    name_ru = models.CharField("Название (RU)", max_length=250)
    name_ky = models.CharField("Название (KG)", max_length=250, blank=True)
    name_en = models.CharField("Название (EN)", max_length=250, blank=True)
    level = models.CharField("Уровень", max_length=10, choices=LEVEL, default="bachelor")
    study_language = models.CharField("Язык обучения", max_length=2, choices=STUDY_LANG, blank=True)
    duration = models.CharField("Срок обучения", max_length=60, blank=True)
    budget_score = models.PositiveSmallIntegerField("Проходной балл ОРТ — бюджет", null=True, blank=True)
    contract_score = models.PositiveSmallIntegerField("Проходной балл ОРТ — контракт", null=True, blank=True)
    contract_price = models.PositiveIntegerField("Контракт, в год", null=True, blank=True)
    is_sample = models.BooleanField("Образец (баллы условные)", default=False)
    is_published = models.BooleanField("Показывать", default=True)
    order = models.PositiveSmallIntegerField("Порядок", default=0)

    class Meta:
        ordering = ["faculty", "order", "name_ru"]
        verbose_name = "Специальность"
        verbose_name_plural = "Специальности"

    def __str__(self):
        return f"{self.name_ru} ({self.faculty.institution.abbr})"

    @property
    def institution(self):
        return self.faculty.institution

    def effective_price(self):
        return self.contract_price or self.faculty.institution.price_min


class ScoreHistory(models.Model):

    program = models.ForeignKey(Program, related_name="history", on_delete=models.CASCADE)
    year = models.PositiveSmallIntegerField("Год")
    budget_score = models.PositiveSmallIntegerField("Бюджет", null=True, blank=True)
    contract_score = models.PositiveSmallIntegerField("Контракт", null=True, blank=True)

    class Meta:
        ordering = ["-year"]
        unique_together = [("program", "year")]
        verbose_name = "Проходной балл за год"
        verbose_name_plural = "Проходные баллы по годам"

    def __str__(self):
        return f"{self.program_id}: {self.year}"


class Story(models.Model):

    ROLE = [("student", _("Студент")), ("alumni", _("Выпускник")), ("parent", _("Родитель"))]

    institution = models.ForeignKey(Institution, related_name="stories", on_delete=models.CASCADE, verbose_name="Вуз / колледж")
    user = models.ForeignKey("auth.User", null=True, blank=True, on_delete=models.SET_NULL, verbose_name="Автор (аккаунт)")
    author_name = models.CharField("Имя автора", max_length=100)
    author_role = models.CharField("Кто автор", max_length=10, choices=ROLE, default="student")
    text = models.TextField("Что бы вы хотели знать до поступления?", max_length=1500)
    is_approved = models.BooleanField("Одобрено", default=False)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created"]
        verbose_name = "Опыт студента"
        verbose_name_plural = "Истории студентов (модерация)"

    def __str__(self):
        return f"{self.author_name} → {self.institution.abbr}"


class Deadline(TrMixin, models.Model):

    KIND = [("apply", _("Приём документов")), ("exam", _("Экзамен / ОРТ")), ("result", _("Результаты / зачисление")), ("other", _("Другое"))]

    institution = models.ForeignKey(Institution, related_name="deadlines", null=True, blank=True,
                                    on_delete=models.CASCADE, verbose_name="Вуз / колледж")
    kind = models.CharField("Вид", max_length=6, choices=KIND, default="apply")
    title_ru = models.CharField("Название (RU)", max_length=250)
    title_ky = models.CharField("Название (KG)", max_length=250, blank=True)
    title_en = models.CharField("Название (EN)", max_length=250, blank=True)
    date = models.DateField("Дата")
    url = models.URLField("Ссылка", blank=True)
    is_published = models.BooleanField("Показывать", default=True)

    class Meta:
        ordering = ["date"]
        verbose_name = "Срок (дедлайн)"
        verbose_name_plural = "Сроки и дедлайны"

    def __str__(self):
        return f"{self.date} — {self.title_ru}"
