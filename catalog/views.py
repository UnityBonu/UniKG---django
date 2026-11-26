from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from django.utils.translation import gettext_lazy as _

from core.models import DocRequirement

from .models import City, Direction, Institution, Language, Program, Story


def _int(value, default=None):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def institution_list(request, kind):
    g = request.GET
    qs = (Institution.objects.filter(kind=kind, is_published=True)
          .select_related("city").prefetch_related("languages", "directions", "photos"))

    q = g.get("q", "").strip()
    if q:
        qs = qs.filter(Q(abbr__icontains=q) | Q(name_ru__icontains=q) | Q(name_ky__icontains=q) |
                       Q(name_en__icontains=q) | Q(address__icontains=q) | Q(city__name_ru__icontains=q))
    city = g.get("city", "")
    if city:
        qs = qs.filter(city__slug=city)
    if kind == "uni":
        if g.get("type") in ("state", "private"):
            qs = qs.filter(inst_type=g["type"])
        if g.get("field") == "med":
            qs = qs.filter(is_medical=True)
        elif g.get("field") == "non":
            qs = qs.filter(is_medical=False)
        if g.get("campus") == "intl":
            qs = qs.filter(is_international=True)
        elif g.get("campus") == "local":
            qs = qs.filter(is_international=False)
        langs = [l for l in g.getlist("lang") if l]
        if langs:
            qs = qs.filter(languages__code__in=langs)
    direction = g.get("dir", "")
    if direction:
        qs = qs.filter(directions__slug=direction)
    max_price = _int(g.get("price"))
    if max_price:
        qs = qs.filter(price_min__isnull=False, price_min__lte=max_price, currency="KGS")
    qs = qs.distinct()

    sort = g.get("sort", "")
    if sort == "price":
        qs = qs.order_by("price_min", "abbr")
    elif sort == "name":
        qs = qs.order_by("abbr")

    page = Paginator(qs, 12).get_page(g.get("page"))
    params = g.copy()
    params.pop("page", None)
    ctx = {
        "kind": kind,
        "page": page,
        "total": page.paginator.count,
        "cities": City.objects.all(),
        "directions": Direction.objects.all(),
        "languages": Language.objects.all(),
        "f": {
            "q": q, "city": city, "type": g.get("type", ""), "field": g.get("field", ""),
            "campus": g.get("campus", ""), "lang": g.getlist("lang"), "dir": direction,
            "price": max_price or "", "sort": sort,
        },
        "qs_base": params.urlencode(),
        "table_rows": page.object_list if kind == "uni" else [],
    }
    return render(request, "catalog/list.html", ctx)


def institution_detail(request, kind, slug):
    inst = get_object_or_404(
        Institution.objects.select_related("city").prefetch_related(
            "languages", "directions", "photos", "achievements", "alumni",
            "faculties__programs__direction", "faculties__programs__history"),
        slug=slug, kind=kind, is_published=True,
    )
    scope = "uni" if kind == "uni" else "col"
    ctx = {
        "inst": inst,
        "stories": inst.stories.filter(is_approved=True)[:20],
        "deadlines": inst.deadlines.filter(is_published=True, date__gte=date.today())[:6],
        "doc_rows": DocRequirement.objects.filter(scope=scope),
        "is_fav": False,
        "story_roles": Story.ROLE,
    }
    user = request.user
    if user.is_authenticated:
        ctx["is_fav"] = user.favorite_set.filter(institution=inst).exists()
    return render(request, "catalog/detail.html", ctx)


def programs(request):
    g = request.GET
    qs = (Program.objects.filter(is_published=True, faculty__institution__is_published=True)
          .select_related("faculty__institution__city", "direction"))
    q = g.get("q", "").strip()
    if q:
        qs = qs.filter(Q(name_ru__icontains=q) | Q(name_ky__icontains=q) | Q(name_en__icontains=q) |
                       Q(faculty__name_ru__icontains=q) | Q(faculty__institution__abbr__icontains=q))
    direction = g.get("dir", "")
    if direction:
        qs = qs.filter(direction__slug=direction)
    level = g.get("level", "")
    if level:
        qs = qs.filter(level=level)
    page = Paginator(qs, 20).get_page(g.get("page"))
    params = g.copy()
    params.pop("page", None)
    return render(request, "catalog/programs.html", {
        "page": page, "directions": Direction.objects.all(), "levels": Program.LEVEL,
        "f": {"q": q, "dir": direction, "level": level}, "qs_base": params.urlencode(),
    })


def compare(request):
    slugs = [s for s in request.GET.get("s", "").split(",") if s][:4]
    items = list(Institution.objects.filter(slug__in=slugs, is_published=True)
                 .select_related("city").prefetch_related("languages", "directions"))
    items.sort(key=lambda i: slugs.index(i.slug))
    return render(request, "catalog/compare.html", {"items": items, "slugs": slugs})


@login_required
@require_POST
def story_create(request, slug):
    inst = get_object_or_404(Institution, slug=slug, is_published=True)
    text = request.POST.get("text", "").strip()
    name = request.POST.get("author_name", "").strip() or request.user.get_username()
    role = request.POST.get("author_role", "student")
    if role not in dict(Story.ROLE):
        role = "student"
    if len(text) < 20:
        messages.error(request, _("Текст слишком короткий (минимум 20 символов)."))
    else:
        Story.objects.create(institution=inst, user=request.user, author_name=name[:100],
                             author_role=role, text=text[:1500])
        messages.success(request, _("Спасибо! История появится после проверки администратором."))
    return redirect(inst.get_absolute_url())
