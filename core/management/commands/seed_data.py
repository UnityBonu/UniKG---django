import json
from datetime import date, datetime

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from blog.models import Category, Post
from catalog.models import (Achievement, Alumnus, City, Deadline, Direction, Faculty, Institution,
                            InstitutionPhoto, Language, Program, ScoreHistory)
from core.models import FAQ, DocRequirement, Grant, SiteSettings
from tools.models import (CareerOption, CareerQuestion, CityLiving, OptionWeight, PracticeChoice,
                          PracticeQuestion)

SEED = settings.BASE_DIR / "seed"

LANGUAGES = [("ru", "Русский", "RU"), ("ky", "Кыргызский", "KG"), ("en", "Английский", "EN"), ("tr", "Турецкий", "TR")]

DOC_ROWS = [

    ("uni", ("Паспорт или ID-карта", "Паспорт же ID-карта", "Passport or ID card"),
     ("Страница с фото, именем и датой рождения.", "Сүрөтү, аты-жөнү жана туулган күнү бар бет.", "The page with photo, name and date of birth."), "req", "req"),
    ("uni", ("Аттестат или диплом колледжа", "Аттестат же колледж диплому", "School or college diploma"),
     ("Иностранцам — с переводом и легализацией (апостиль).", "Чет элдиктерге — котормо жана легалдаштыруу (апостиль) менен.", "Foreign applicants: with translation and legalisation (apostille)."), "req", "req"),
    ("uni", ("Сертификат ОРТ", "ЖРТ сертификаты", "ORT certificate"),
     ("Результат Общереспубликанского тестирования.", "Жалпы республикалык тестирлөөнүн жыйынтыгы.", "National test result."), "req", "ask"),
    ("uni", ("Мед. справка 086-У", "086-У медициналык справка", "Medical certificate 086-U"),
     ("Вуз может запросить при зачислении.", "ЖОЖ кабыл алууда сурашы мүмкүн.", "A university may ask for it at enrolment."), "maybe", "semi"),
    ("uni", ("Справка об отсутствии ВИЧ", "ВИЧ жоктугу тууралуу справка", "HIV-negative certificate"),
     ("Обычно — для иностранных абитуриентов.", "Адатта — чет элдик абитуриенттер үчүн.", "Usually for international applicants."), "none", "semi"),
    ("uni", ("Фото 3×4", "3×4 сүрөт", "3×4 photo"),
     ("Для личного дела.", "Жеке иш үчүн.", "For the student file."), "maybe", "maybe"),
    ("uni", ("Документы на льготу", "Жеңилдик документтери", "Benefit documents"),
     ("Только если претендуете на льготы.", "Жеңилдикке дооматтансаңыз гана.", "Only if you claim a benefit."), "maybe", "none"),
    ("col", ("Паспорт или ID-карта", "Паспорт же ID-карта", "Passport or ID card"),
     ("Данные с фото, ФИО и датой рождения.", "Сүрөтү, аты-жөнү жана туулган күнү бар бет.", "Page with photo, name and date of birth."), "req", "req"),
    ("col", ("Аттестат", "Аттестат", "School certificate"),
     ("9 класс — об основном общем, 11 класс — о среднем общем образовании.", "9-класс — негизги, 11-класс — орто жалпы билим тууралуу.", "Basic (grade 9) or secondary (grade 11) education."), "req", "req"),
    ("col", ("Сертификат ОРТ", "ЖРТ сертификаты", "ORT certificate"),
     ("С 2026 года обязателен при поступлении на базе 11 класса.", "2026-жылдан 11-класстын базасында милдеттүү.", "Required from 2026 for entry after grade 11."), "ask", "req"),
    ("col", ("Мед. справка 086-У", "086-У медициналык справка", "Medical certificate 086-U"),
     ("Колледж может запросить при зачислении.", "Колледж кабыл алууда сурашы мүмкүн.", "May be requested at enrolment."), "maybe", "maybe"),
    ("col", ("Фото 3×4", "3×4 сүрөт", "3×4 photo"),
     ("Для личного дела.", "Жеке иш үчүн.", "For the student file."), "maybe", "maybe"),
]

FAQS = [
    (("Какие университеты есть на UniKG?", "UniKG'де кайсы университеттер бар?", "Which universities are on UniKG?"),
     ("В Кыргызстане 85 вузов: 30 государственных и 55 частных. Каталог UniKG пополняется — начните со страницы «Вузы».",
      "Кыргызстанда 85 ЖОЖ бар: 30 мамлекеттик жана 55 жеке. UniKG каталогу толукталууда — «ЖОЖдор» бетинен баштаңыз.",
      "Kyrgyzstan has 85 universities: 30 state and 55 private. The UniKG catalog keeps growing — start on the Universities page.")),
    (("Нужно ли знать язык обучения?", "Окуу тилин билүү керекпи?", "Do I need to know the language of instruction?"),
     ("Да, это зависит от программы: обучение идёт на русском, кыргызском или английском. В каталоге можно отфильтровать вузы по языку.",
      "Ооба, программага жараша: орус, кыргыз же англис тилинде. Каталогдо ЖОЖдорду тил боюнча чыпкалай аласыз.",
      "Yes, it depends on the program: Russian, Kyrgyz or English. You can filter the catalog by language.")),
    (("Какие документы загружать?", "Кандай документтерди жүктөө керек?", "Which documents should I upload?"),
     ("Паспорт, аттестат (или диплом колледжа) и сертификат ОРТ. Полный список — в блоке «Перед началом».",
      "Паспорт, аттестат (же колледж диплому) жана ЖРТ сертификаты. Толук тизме — «Баштоодон мурун» блогунда.",
      "Passport, school or college diploma and ORT certificate. See the full list in “Before you start”.")),
    (("Как подать заявку на государственный грант?", "Мамлекеттик грантка кантип арыз берем?", "How do I apply for a state grant?"),
     ("Конкурс на гранты проходит через официальный портал Министерства (student.edu.gov.kg). UniKG помогает выбрать вуз и подготовить документы.",
      "Гранттарга сынак Министрликтин расмий порталы аркылуу өтөт (student.edu.gov.kg). UniKG ЖОЖ тандоого жана документтерди даярдоого жардам берет.",
      "The grant contest runs through the Ministry's official portal (student.edu.gov.kg). UniKG helps you choose a university and prepare documents.")),
    (("Сколько ждать решение?", "Чечимди канча күтөм?", "How long until a decision?"),
     ("Сроки задаёт приёмная комиссия вуза или Министерство; даты публикуются во время приёмной кампании.",
      "Мөөнөттү ЖОЖдун кабыл алуу комиссиясы же Министрлик белгилейт; күндөр кабыл алуу кампаниясында жарыяланат.",
      "Deadlines are set by the university or the Ministry and published during the admission campaign.")),
]

GRANTS = [
    (("Государственный грант", "Мамлекеттик грант", "State grant"),
     ("Бюджетные места для высоких баллов.", "Жогорку балл топтогондор үчүн бюджеттик орундар.", "Tuition-free places for top scores."), "https://student.edu.gov.kg"),
    (("Международные программы", "Эл аралык программалар", "International programs"),
     ("Стипендии для учёбы и обмена за рубежом.", "Чет өлкөдө окуу жана алмашуу стипендиялары.", "Scholarships for study and exchange abroad."), ""),
    (("Льготы вузов", "ЖОЖдун жеңилдиктери", "University discounts"),
     ("У каждого вуза свои скидки.", "Ар бир ЖОЖдун өзүнүн скидкалары бар.", "Each university has its own discounts."), ""),
]


CAREER = [
    (("Что вам интереснее делать в свободное время?", "Бош убакытта эмне кылганды жактырасыз?", "What do you enjoy most in your free time?"), [
        (("Разбираться, как устроены компьютеры и приложения", "Компьютерлер жана тиркемелер кантип иштээрин түшүнүү", "Figuring out how computers and apps work"), [("it", 2)]),
        (("Помогать людям и заботиться о здоровье", "Адамдарга жардам берип, ден соолукка кам көрүү", "Helping people and looking after health"), [("med", 2)]),
        (("Читать, спорить, разбираться в справедливости", "Окуу, талкуулоо, адилеттүүлүктү талдоо", "Reading, debating, working out what is fair"), [("law", 2), ("hum", 1)]),
    ]),
    (("Какой школьный предмет даётся легче всего?", "Мектепте кайсы сабак оңой?", "Which school subject comes easiest?"), [
        (("Математика и физика", "Математика жана физика", "Math and physics"), [("tech", 2), ("it", 1)]),
        (("Биология и химия", "Биология жана химия", "Biology and chemistry"), [("med", 2), ("agro", 1)]),
        (("Литература и языки", "Адабият жана тилдер", "Literature and languages"), [("hum", 2), ("ped", 1)]),
    ]),
    (("Какая работа вам ближе?", "Кандай иш жакыныраак?", "Which kind of work suits you?"), [
        (("Строить, проектировать, ремонтировать", "Куруу, долбоорлоо, оңдоо", "Building, designing, repairing"), [("tech", 2)]),
        (("Считать деньги, планировать бизнес", "Акчаны эсептөө, бизнести пландоо", "Counting money, planning a business"), [("econ", 2)]),
        (("Учить и объяснять другим", "Башкаларга үйрөтүү жана түшүндүрүү", "Teaching and explaining to others"), [("ped", 2)]),
    ]),
    (("Где бы вы хотели работать?", "Кайда иштегиңиз келет?", "Where would you like to work?"), [
        (("В офисе технологической компании", "Технологиялык компаниянын кеңсесинде", "In a tech company office"), [("it", 2)]),
        (("На природе, с землёй и животными", "Табиятта, жер жана жаныбарлар менен", "Outdoors, with land and animals"), [("agro", 2)]),
        (("На руднике, месторождении или электростанции", "Кенде, кен чыгарууда же электр станциясында", "At a mine, a deposit or a power plant"), [("mining", 2), ("tech", 1)]),
    ]),
    (("Что для вас важнее в профессии?", "Кесипте сиз үчүн эмне маанилүү?", "What matters most to you in a career?"), [
        (("Высокий доход и карьерный рост", "Жогорку киреше жана карьера", "High income and career growth"), [("econ", 2), ("it", 1)]),
        (("Приносить пользу обществу", "Коомго пайда алып келүү", "Being useful to society"), [("med", 2), ("ped", 1)]),
        (("Свобода творчества и самовыражения", "Чыгармачылык жана өзүн көрсөтүү эркиндиги", "Creative freedom and self-expression"), [("hum", 2)]),
    ]),
    (("Как вы решаете сложную задачу?", "Татаал маселени кантип чечесиз?", "How do you tackle a hard problem?"), [
        (("Разбиваю на логические шаги и пишу алгоритм", "Логикалык кадамдарга бөлүп, алгоритм жазам", "Break it into logical steps and write an algorithm"), [("it", 2)]),
        (("Ищу правила и прецеденты", "Эрежелерди жана мисалдарды издейм", "Look for rules and precedents"), [("law", 2)]),
        (("Советуюсь с людьми и ищу компромисс", "Адамдар менен кеңешип, макулдашууга келем", "Consult people and look for a compromise"), [("ped", 2), ("hum", 1)]),
    ]),
    (("Какой проект вам интереснее?", "Кайсы долбоор кызыктуураак?", "Which project sounds most interesting?"), [
        (("Построить мост или дорогу", "Көпүрө же жол куруу", "Build a bridge or a road"), [("tech", 2)]),
        (("Открыть клинику или аптеку", "Клиника же дарыкана ачуу", "Open a clinic or a pharmacy"), [("med", 2)]),
        (("Запустить ферму или агробизнес", "Ферма же агробизнес баштоо", "Launch a farm or an agribusiness"), [("agro", 2), ("econ", 1)]),
    ]),
    (("Что ближе вам по характеру?", "Мүнөзүңүзгө кайсы жакыныраак?", "Which describes you best?"), [
        (("Терпеливый, люблю работать с детьми и молодёжью", "Чыдамдуумун, балдар жана жаштар менен иштегенди жакшы көрөм", "Patient, I like working with children and young people"), [("ped", 2)]),
        (("Любопытный, люблю языки и культуры", "Кызыгуучумун, тилдерди жана маданияттарды жакшы көрөм", "Curious, I love languages and cultures"), [("hum", 2)]),
        (("Практичный, люблю считать и анализировать", "Практикалык, эсептеп талдаганды жакшы көрөм", "Practical, I like counting and analysing"), [("econ", 2), ("law", 1)]),
    ]),
]


DEMO_PROGRAMS = {
    "knu": [("Факультет информационных технологий", "it"), ("Юридический факультет", "law"), ("Педагогический факультет", "ped"), ("Экономический факультет", "econ")],
    "krsu": [("Юридический факультет", "law"), ("Экономический факультет", "econ"), ("Факультет информационных технологий", "it")],
    "kgma": [("Лечебный факультет", "med")],
    "kgtu": [("Факультет информационных технологий", "it")],
    "keu": [("Факультет экономики", "econ")],
    "bgu": [("Педагогический факультет", "ped")],
    "alatoo": [("Факультет информационных технологий", "it"), ("Факультет экономики", "econ")],
    "auca": [("Факультет экономики", "econ"), ("Факультет информационных технологий", "it")],
}
DEMO_PROG = {
    "med": ("Медицина", "Медицина", "Medicine", "med", 200, 150),
    "it": ("Информатика", "Информатика", "Computer science", "it", 180, 130),
    "law": ("Юриспруденция", "Укук таануу", "Law", "law", 170, 120),
    "econ": ("Экономика", "Экономика", "Economics", "econ", 160, 110),
    "ped": ("Педагогика", "Педагогика", "Education", "ped", 130, 90),
}
DEMO_LIVING = {
    "bishkek": (12000, 8000, 1500, 3000), "osh": (8000, 6500, 1000, 2500), "jalal": (7000, 6000, 1000, 2000),
    "karakol": (7500, 6500, 1000, 2000), "naryn": (6000, 6000, 800, 2000), "shopokov": (6500, 6000, 900, 2000),
}
DEMO_PRACTICE = [
    ("ru", "math", "Чему равно 15% от 240?", ["36", "24", "30", "42"], 0, "240 × 0,15 = 36."),
    ("ru", "math", "Решите уравнение: 3x − 7 = 11", ["6", "5", "7", "8"], 0, "3x = 18, значит x = 6."),
    ("ru", "grammar", "Какое слово написано правильно?", ["прекрасный", "прикрасный", "прэкрасный", "прекросный"], 0, "Правильно: «прекрасный»."),
    ("ky", "math", "240тын 15% канча?", ["36", "24", "30", "42"], 0, "240 × 0,15 = 36."),
    ("ky", "math", "3x − 7 = 11 теңдемесин чыгарыңыз", ["6", "5", "7", "8"], 0, "3x = 18, демек x = 6."),
    ("ky", "math", "12 × 8 канча болот?", ["96", "84", "108", "86"], 0, "12 × 8 = 96."),
]


def attach(field, path, name=None):
    if getattr(field, "name", "") or not path.exists():
        return False
    with open(path, "rb") as fh:
        field.save(name or path.name, File(fh), save=True)
    return True


def find_media(folder, slug):
    for ext in ("png", "jpg", "jpeg", "webp"):
        p = SEED / "media" / folder / f"{slug}.{ext}"
        if p.exists():
            return p
    return None


class Command(BaseCommand):
    help = "Загрузить в базу данные старого сайта (вузы, колледжи, блог, FAQ …)."

    def add_arguments(self, parser):
        parser.add_argument("--demo", action="store_true",
                            help="Добавить ОБРАЗЦЫ: специальности с баллами, сроки, расходы, вопросы ЖРТ")

    @transaction.atomic
    def handle(self, *args, **opts):
        data = json.loads((SEED / "data.json").read_text(encoding="utf-8"))
        blog = json.loads((SEED / "blog.json").read_text(encoding="utf-8"))

        SiteSettings.load()
        langs = {}
        for code, name, short in LANGUAGES:
            langs[code], _ = Language.objects.get_or_create(code=code, defaults={"name": name, "short": short})

        cities = {}
        for i, (slug, n) in enumerate(data["CITIES"].items()):
            cities[slug], _ = City.objects.get_or_create(
                slug=slug, defaults={"name_ru": n["ru"], "name_ky": n["ky"], "name_en": n["en"], "order": i})

        dirs = {}
        for i, (slug, n) in enumerate(data["DIRECTIONS"].items()):
            dirs[slug], _ = Direction.objects.get_or_create(
                slug=slug, defaults={"name_ru": n["ru"], "name_ky": n["ky"], "name_en": n["en"], "order": i})

        n_inst = 0
        for i, u in enumerate(data["UNIS"]):
            note = u.get("note") or {}
            inst, created = Institution.objects.get_or_create(slug=u["id"], defaults=dict(
                kind="uni", abbr=u["abbr"], name_ru=u["name"], city=cities.get(u["city"]),
                address=u.get("addr", ""), inst_type=u.get("type") or "", is_medical=bool(u.get("med")),
                is_international=bool(u.get("intl")), founded=u.get("founded"),
                note_ru=note.get("ru", ""), note_ky=note.get("ky", ""), note_en=note.get("en", ""),
                about_ru=u.get("about", ""), price_min=u.get("price"), order=i))
            if created:
                n_inst += 1
                inst.languages.set([langs[c] for c in (u.get("langs") or []) if c in langs])
                if u.get("med"):
                    inst.directions.add(dirs["med"])
                for j, a in enumerate(u.get("ach") or []):
                    Achievement.objects.create(institution=inst, text_ru=a, order=j)
                for j, a in enumerate(u.get("alumni") or []):
                    Alumnus.objects.create(institution=inst, name=a["n"], description_ru=a["d"], order=j)
            logo = find_media("logos", u["id"])
            if logo:
                attach(inst.logo, logo)
            photo = find_media("photos", u["id"])
            if photo and not inst.photos.exists():
                with open(photo, "rb") as fh:
                    ph = InstitutionPhoto(institution=inst, order=0)
                    ph.image.save(photo.name, File(fh), save=True)
                attach(inst.cover, photo)

        for i, c in enumerate(data["COLLEGES"]):
            inst, created = Institution.objects.get_or_create(slug=c["id"], defaults=dict(
                kind="col", abbr=c["abbr"], name_ru=c["name"], address=c.get("addr", ""), founded=c.get("founded"),
                about_ru=c.get("about", ""), study_terms=c.get("base", ""), warning=c.get("warn", ""),
                price_min=c.get("min"), price_max=c.get("max"), currency=c.get("cur", "KGS"), order=100 + i))
            if created:
                n_inst += 1
                inst.directions.set([dirs[t] for t in c.get("tags", []) if t in dirs])
            logo = find_media("logos", c["id"])
            if logo:
                attach(inst.logo, logo)


        for i, (slug, n) in enumerate(blog["cats"].items()):
            Category.objects.get_or_create(slug=slug, defaults={"name_ru": n["ru"], "name_ky": n["ky"], "name_en": n["en"], "order": i})
        Category.objects.get_or_create(slug="news", defaults={"name_ru": "Новости", "name_ky": "Жаңылыктар", "name_en": "News", "order": 99})
        for p in blog["posts"]:
            when = timezone.make_aware(datetime.strptime(p["date"] + " 10:00", "%Y-%m-%d %H:%M"))
            post, created = Post.objects.get_or_create(slug=p["slug"], defaults=dict(
                category=Category.objects.get(slug=p["cat"]),
                title_ru=p["title"]["ru"], title_ky=p["title"]["ky"], title_en=p["title"]["en"],
                excerpt_ru=p["excerpt"]["ru"], excerpt_ky=p["excerpt"]["ky"], excerpt_en=p["excerpt"]["en"],
                body_ru=p["body_ru"], read_minutes=p["read"], published_at=when))
            if p["cover"]:
                attach(post.cover, SEED / "media" / "blog" / p["cover"])

        for i, (q, a) in enumerate(FAQS):
            FAQ.objects.get_or_create(question_ru=q[0], defaults=dict(
                question_ky=q[1], question_en=q[2], answer_ru=a[0], answer_ky=a[1], answer_en=a[2], order=i))
        for i, (t, d, link) in enumerate(GRANTS):
            Grant.objects.get_or_create(title_ru=t[0], defaults=dict(
                title_ky=t[1], title_en=t[2], description_ru=d[0], description_ky=d[1], description_en=d[2], link=link, order=i))
        for i, (scope, n, d, sa, sb) in enumerate(DOC_ROWS):
            DocRequirement.objects.get_or_create(scope=scope, name_ru=n[0], defaults=dict(
                name_ky=n[1], name_en=n[2], desc_ru=d[0], desc_ky=d[1], desc_en=d[2], status_a=sa, status_b=sb, order=i))

        if not CareerQuestion.objects.exists():
            for qi, (q, options) in enumerate(CAREER):
                question = CareerQuestion.objects.create(text_ru=q[0], text_ky=q[1], text_en=q[2], order=qi)
                for oi, (o, weights) in enumerate(options):
                    opt = CareerOption.objects.create(question=question, text_ru=o[0], text_ky=o[1], text_en=o[2], order=oi)
                    for slug, w in weights:
                        OptionWeight.objects.create(option=opt, direction=dirs[slug], weight=w)

        if opts["demo"]:
            self.demo(cities, dirs)

        self.stdout.write(self.style.SUCCESS(
            f"Готово. Новых вузов/колледжей: {n_inst}. Всего: {Institution.objects.count()}. "
            f"Статей: {Post.objects.count()}."))
        if opts["demo"]:
            self.stdout.write(self.style.WARNING("Образцы (баллы, сроки, расходы) условные — замените в админке реальными."))

    def demo(self, cities, dirs):
        for slug, items in DEMO_PROGRAMS.items():
            inst = Institution.objects.filter(slug=slug).first()
            if not inst or inst.faculties.exists():
                continue
            for fi, (fname, key) in enumerate(items):
                faculty = Faculty.objects.create(institution=inst, name_ru=fname, order=fi)
                ru, ky, en, d, b, c = DEMO_PROG[key]
                prog = Program.objects.create(
                    faculty=faculty, direction=dirs[d], name_ru=ru, name_ky=ky, name_en=en, level="bachelor",
                    duration="4 года" if key != "med" else "6 лет", budget_score=b, contract_score=c,
                    contract_price=40000 + 5000 * (fi % 4), is_sample=True)
                ScoreHistory.objects.create(program=prog, year=2024, budget_score=b - 6, contract_score=c - 4)
                ScoreHistory.objects.create(program=prog, year=2025, budget_score=b - 2, contract_score=c - 1)

        for slug, (rent, food, transport, other) in DEMO_LIVING.items():
            if slug in cities:
                CityLiving.objects.get_or_create(city=cities[slug], defaults=dict(
                    rent_month=rent, food_month=food, transport_month=transport, other_month=other,
                    is_sample=True, note="Образец — замените реальными данными"))

        if not Deadline.objects.exists():
            Deadline.objects.create(kind="exam", title_ru="ОРТ: основная сессия (образец)", title_ky="ЖРТ: негизги сессия (үлгү)",
                                    title_en="ORT main session (sample)", date=date(2027, 5, 15))
            Deadline.objects.create(kind="apply", title_ru="Начало приёма документов (образец)", title_ky="Документ кабыл алуунун башталышы (үлгү)",
                                    title_en="Applications open (sample)", date=date(2027, 6, 20))
            for slug, d in (("knu", date(2027, 7, 25)), ("kgma", date(2027, 7, 15)), ("kgtu", date(2027, 7, 30))):
                inst = Institution.objects.filter(slug=slug).first()
                if inst:
                    Deadline.objects.create(institution=inst, kind="apply", title_ru="Окончание приёма документов (образец)",
                                            title_ky="Документ кабыл алуунун аякташы (үлгү)", title_en="Application deadline (sample)", date=d)

        if not PracticeQuestion.objects.exists():
            for lang, subj, text, choices, right, expl in DEMO_PRACTICE:
                q = PracticeQuestion.objects.create(lang=lang, subject=subj, text=text, explanation=expl, is_sample=True)
                for i, c in enumerate(choices):
                    PracticeChoice.objects.create(question=q, text=c, is_correct=(i == right))
