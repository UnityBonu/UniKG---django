import random
from collections import Counter, OrderedDict
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_POST

from django.utils.translation import gettext_lazy as _

from catalog.models import City, Direction, Institution, Language, Program
from core.models import SiteSettings

from .models import CareerQuestion, CityLiving, PracticeAttempt, PracticeChoice, PracticeQuestion


def _int(v, default=None):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def hub(request):
    return render(request, "tools/hub.html")


LEVELS = [("safe", _("Надёжно")), ("real", _("Реально")), ("risky", _("Рискованно"))]


def _level(margin):
    if margin >= 15:
        return "safe"
    if margin >= 0:
        return "real"
    if margin >= -10:
        return "risky"
    return None


def evaluate(program, score):
    b = _level(score - program.budget_score) if program.budget_score else None
    c = _level(score - program.contract_score) if program.contract_score else None
    if b in ("safe", "real"):
        return "budget", b, score - program.budget_score
    if c in ("safe", "real"):
        return "contract", c, score - program.contract_score
    if b == "risky":
        return "budget", b, score - program.budget_score
    if c == "risky":
        return "contract", c, score - program.contract_score
    return None


def match(request):
    g = request.GET
    score = _int(g.get("score"))
    if score is None and request.user.is_authenticated and not g:
        score = request.acting_user.profile.ort_score
    f = {"score": score or "", "kind": g.get("kind", ""), "city": g.get("city", ""), "dir": g.get("dir", ""),
         "lang": g.get("lang", ""), "price": _int(g.get("price")) or "", "level": g.get("level", "")}
    ctx = {"f": f, "cities": City.objects.all(), "directions": Direction.objects.all(),
           "languages": Language.objects.all(), "levels": Program.LEVEL, "groups": None,
           "level_defs": LEVELS}
    if score is not None and 60 <= score <= 245:
        rate = float(SiteSettings.load().usd_rate)
        qs = (Program.objects.filter(is_published=True, faculty__institution__is_published=True)
              .select_related("faculty__institution__city", "direction"))
        if f["kind"] in ("uni", "col"):
            qs = qs.filter(faculty__institution__kind=f["kind"])
        if f["city"]:
            qs = qs.filter(faculty__institution__city__slug=f["city"])
        if f["dir"]:
            qs = qs.filter(direction__slug=f["dir"])
        if f["lang"]:
            qs = qs.filter(Q(study_language=f["lang"]) | Q(study_language="", faculty__institution__languages__code=f["lang"]))
        if f["level"]:
            qs = qs.filter(level=f["level"])
        groups = OrderedDict((k, []) for k, label in LEVELS)
        skipped = 0
        seen = set()
        for p in qs.distinct():
            if p.pk in seen:
                continue
            seen.add(p.pk)
            res = evaluate(p, score)
            if res is None:
                if not p.budget_score and not p.contract_score:
                    skipped += 1
                continue
            tier, level, margin = res
            inst = p.faculty.institution
            price = p.effective_price()
            price_kgs = None
            if price:
                price_kgs = price * rate if inst.currency == "USD" else price
            if f["price"] and tier == "contract" and price_kgs and price_kgs > f["price"]:
                continue
            groups[level].append({"p": p, "inst": inst, "tier": tier, "margin": margin, "price": price,
                                  "currency": inst.currency, "history": list(p.history.all()[:3])})
        for k in groups:
            groups[k].sort(key=lambda r: (0 if r["tier"] == "budget" else 1, -r["margin"]))
            groups[k] = groups[k][:30]
        ctx.update({"groups": groups, "skipped": skipped, "total": sum(len(v) for v in groups.values()),
                    "score": score})
    elif f["score"]:
        ctx["error"] = True
    return render(request, "tools/match.html", ctx)


def career(request):
    questions = list(CareerQuestion.objects.filter(is_published=True).prefetch_related("options__weights__direction"))
    if request.method == "POST":
        scores = Counter()
        answered = 0
        for q in questions:
            oid = _int(request.POST.get(f"q_{q.pk}"))
            opt = next((o for o in q.options.all() if o.pk == oid), None)
            if not opt:
                continue
            answered += 1
            for w in opt.weights.all():
                scores[w.direction_id] += w.weight
        if answered == 0:
            return render(request, "tools/career.html", {"questions": questions, "error": True})
        dirs = {d.pk: d for d in Direction.objects.filter(pk__in=list(scores))}
        ranked = [(dirs[pk], sc) for pk, sc in scores.most_common(3) if pk in dirs and sc > 0]
        top = ranked[0][1] if ranked else 1
        results = []
        for d, sc in ranked:
            progs = (Program.objects.filter(direction=d, is_published=True, faculty__institution__is_published=True)
                     .select_related("faculty__institution")[:6])
            insts = Institution.objects.filter(directions=d, is_published=True)[:6]
            results.append({"direction": d, "score": sc, "pct": round(sc / top * 100), "programs": progs, "insts": insts})
        return render(request, "tools/career_result.html", {"results": results, "answered": answered})
    return render(request, "tools/career.html", {"questions": questions})


def cost(request):
    g = request.GET
    insts = Institution.objects.filter(is_published=True).select_related("city").order_by("kind", "abbr")
    f = {"inst": g.get("inst", ""), "housing": g.get("housing", "dorm"), "months": _int(g.get("months"), 10)}
    if f["housing"] not in ("dorm", "rent", "family"):
        f["housing"] = "dorm"
    if f["months"] not in (9, 10, 12):
        f["months"] = 10
    ctx = {"insts": insts, "f": f, "result": None}
    inst = insts.filter(slug=f["inst"]).first() if f["inst"] else None
    if inst:
        rate = float(SiteSettings.load().usd_rate)
        tuition = inst.price_min or 0
        if inst.currency == "USD":
            tuition = round(tuition * rate)
        living = CityLiving.objects.filter(city=inst.city).first() if inst.city_id else None
        notes = []
        housing_m = 0
        if f["housing"] == "dorm":
            if inst.has_dormitory and inst.dorm_price_month is not None:
                housing_m = inst.dorm_price_month
            elif living:
                housing_m = living.rent_month
                notes.append("dorm_missing")
        elif f["housing"] == "rent":
            housing_m = living.rent_month if living else 0
        months = f["months"]
        rows = [("tuition", tuition), ("housing", housing_m * months)]
        if living:
            rows += [("food", living.food_month * months), ("transport", living.transport_month * months),
                     ("other", living.other_month * months)]
        total = sum(v for name, v in rows)
        ctx["result"] = {
            "inst": inst, "rows": [(k, v, round(v / total * 100) if total else 0) for k, v in rows],
            "total": total, "per_month": round(total / months) if months else 0,
            "living": living, "notes": notes, "no_price": not inst.price_min,
            "sample": bool(living and living.is_sample), "rate": rate, "usd": inst.currency == "USD",
        }
    return render(request, "tools/cost.html", ctx)


def _streak(user):
    days = {timezone.localtime(c).date() for c in PracticeAttempt.objects.filter(user=user).values_list("created", flat=True)}
    day = timezone.localdate()
    if day not in days:
        day -= timedelta(days=1)
    n = 0
    while day in days:
        n += 1
        day -= timedelta(days=1)
    return n


def _prepare(questions):
    for q in questions:
        q.shuffled = list(q.choices.all())
        random.shuffle(q.shuffled)
    return questions


def prep(request):
    lang = request.GET.get("lang", "ky")
    if lang not in ("ky", "ru"):
        lang = "ky"
    subject = request.GET.get("subject", "")
    qs = PracticeQuestion.objects.filter(is_published=True, lang=lang).prefetch_related("choices")
    if subject:
        qs = qs.filter(subject=subject)
    done = set()
    stats = None
    if request.user.is_authenticated:
        u = request.acting_user
        done = set(PracticeAttempt.objects.filter(user=u, is_correct=True).values_list("question_id", flat=True))
        total = PracticeAttempt.objects.filter(user=u).count()
        right = PracticeAttempt.objects.filter(user=u, is_correct=True).count()
        stats = {"total": total, "right": right, "pct": round(right / total * 100) if total else 0, "streak": _streak(u)}
    fresh = list(qs.exclude(pk__in=done).order_by("?")[:5])
    if len(fresh) < 5:
        extra = list(qs.filter(pk__in=done).order_by("?")[:5 - len(fresh)])
        fresh += extra
    return render(request, "tools/prep.html", {
        "questions": _prepare(fresh), "lang": lang, "subject": subject, "subjects": PracticeQuestion.SUBJECT,
        "stats": stats, "total_q": qs.count(),
    })


@require_POST
def prep_check(request):
    ids = [i for i in (_int(x) for x in request.POST.getlist("ids")) if i]
    questions = list(PracticeQuestion.objects.filter(pk__in=ids).prefetch_related("choices"))
    results = []
    right = 0
    for q in questions:
        chosen_id = _int(request.POST.get(f"q_{q.pk}"))
        choices = list(q.choices.all())
        chosen = next((c for c in choices if c.pk == chosen_id), None)
        correct = next((c for c in choices if c.is_correct), None)
        ok = bool(chosen and chosen.is_correct)
        right += ok
        results.append({"q": q, "chosen": chosen, "correct": correct, "ok": ok})
        if request.user.is_authenticated:
            PracticeAttempt.objects.create(user=request.acting_user, question=q, choice=chosen, is_correct=ok)
    return render(request, "tools/prep_result.html", {"results": results, "right": right, "total": len(results)})


@login_required
def prep_mistakes(request):
    latest = OrderedDict()
    for a in PracticeAttempt.objects.filter(user=request.acting_user).select_related("question", "choice").order_by("-created"):
        latest.setdefault(a.question_id, a)
    wrong = [a for a in latest.values() if not a.is_correct]
    items = []
    for a in wrong:
        correct = PracticeChoice.objects.filter(question=a.question, is_correct=True).first()
        items.append({"q": a.question, "chosen": a.choice, "correct": correct})
    return render(request, "tools/prep_mistakes.html", {"items": items})
