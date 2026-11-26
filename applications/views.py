import os
from collections import OrderedDict
from datetime import date

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.forms import BasicsForm
from accounts.models import Profile
from django.utils.translation import gettext_lazy as _

from catalog.models import Direction, Institution

from .models import DOC_KINDS, Application, UserDocument
from .services import (DOC_HELP, DOC_TITLES, build_ics, check_upload, required_docs, user_deadlines)


def _stats(user):
    apps = list(Application.objects.filter(user=user).select_related("institution", "program", "direction"))
    profile = user.profile
    req = required_docs(profile, [a.institution for a in apps]) if apps else []
    have_set = set(UserDocument.objects.filter(user=user).values_list("kind", flat=True))
    return {
        "apps": apps,
        "req": req,
        "have": [k for k in req if k in have_set],
        "miss": [k for k in req if k not in have_set],
        "profile": profile,
    }


def _doc_label(kind):
    return DOC_TITLES.get(kind, kind)


@login_required
def dashboard(request):
    user = request.acting_user
    s = _stats(user)
    profile = s["profile"]
    sections = [
        (profile.basics_done, _("Основные данные")),
        (bool(s["apps"]) and all(a.program_id or a.direction_id for a in s["apps"]), _("Учёба")),
        (bool(s["req"]) and not s["miss"], _("Документы")),
    ]
    done = sum(1 for x in sections if x[0])
    upcoming = list(user_deadlines(user)[:4])
    for d in upcoming:
        d.days_left = (d.date - date.today()).days
    ctx = dict(s, cab_tab="home", sections=sections, done=done, pct=round(done / 3 * 100),
               missing_titles=[_doc_label(k) for k in s["miss"]], upcoming=upcoming,
               n_review=0 if s["miss"] else len(s["apps"]))
    return render(request, "applications/dashboard.html", ctx)


@login_required
def my_applications(request):
    s = _stats(request.acting_user)
    return render(request, "applications/applications.html", dict(s, cab_tab="apps"))


@login_required
def my_documents(request):
    user = request.acting_user
    if request.method == "POST":
        kind = request.POST.get("kind", "")
        uploaded = request.FILES.get("file")
        if kind not in dict(DOC_KINDS) or not uploaded:
            messages.error(request, _("Выберите файл."))
            return redirect("applications:documents")
        errors, warnings = check_upload(uploaded)
        if errors:
            messages.error(request, " ".join(errors))
            return redirect("applications:documents")
        doc, created_ = UserDocument.objects.get_or_create(user=user, kind=kind)
        if doc.file:
            doc.file.delete(save=False)
        ext = os.path.splitext(uploaded.name)[1].lower()
        doc.file.save(f"{kind}{ext}", uploaded, save=False)
        doc.original_name = uploaded.name[:255]
        doc.size = uploaded.size
        doc.quality_note = "\n".join(warnings)
        doc.save()
        if warnings:
            messages.warning(request, _("Загружено, но: %(w)s") % {"w": " ".join(warnings)})
        else:
            messages.success(request, _("Документ загружен"))
        return redirect("applications:documents")

    s = _stats(user)
    docs = {d.kind: d for d in UserDocument.objects.filter(user=user)}
    kinds = s["req"] or required_docs(s["profile"], [])
    rows = [{"kind": k, "title": DOC_TITLES[k], "help": DOC_HELP[k], "doc": docs.get(k),
             "required": k in s["req"]} for k in kinds]
    return render(request, "applications/documents.html", dict(s, cab_tab="docs", rows=rows, max_mb=settings.MAX_DOC_SIZE_MB))


def private_file(request, name):
    doc = get_object_or_404(UserDocument, file=name)
    u = request.user
    allowed = u.is_authenticated and (
        u.is_staff or u.pk == doc.user_id or doc.user.profile.managed_by_id == u.pk
    )
    if not allowed:
        raise Http404()
    return FileResponse(doc.file.open("rb"), filename=doc.original_name or os.path.basename(doc.file.name))


@login_required
def apply_pick(request):
    if request.method == "POST":
        slugs = request.POST.getlist("inst")
        if not slugs:
            messages.error(request, _("Выберите хотя бы одно учебное заведение."))
        else:
            request.session["apply_picks"] = slugs
            return redirect("applications:apply_details")
    preselect = request.GET.get("add", "")
    selected = set(request.session.get("apply_picks", []))
    if preselect:
        selected.add(preselect)
    groups = [
        (_("Университеты"), Institution.objects.filter(kind="uni", is_published=True).select_related("city")),
        (_("Колледжи"), Institution.objects.filter(kind="col", is_published=True).select_related("city")),
    ]
    applied = set(Application.objects.filter(user=request.acting_user).values_list("institution__slug", flat=True))
    return render(request, "applications/apply_pick.html", {"groups": groups, "selected": selected, "applied": applied})


@login_required
def apply_details(request):
    user = request.acting_user
    slugs = request.session.get("apply_picks", [])
    insts = list(Institution.objects.filter(slug__in=slugs, is_published=True)
                 .prefetch_related("faculties__programs", "directions"))
    if not insts:
        return redirect("applications:apply_pick")
    profile = user.profile
    need_basics = not profile.basics_done
    pform = BasicsForm(request.POST or None, instance=profile) if need_basics else None

    if request.method == "POST":
        if pform is not None and not pform.is_valid():
            pass
        else:
            if pform is not None:
                pform.save()
            created = 0
            for inst in insts:
                prog_id = request.POST.get(f"program_{inst.pk}") or None
                dir_id = request.POST.get(f"direction_{inst.pk}") or None
                level = "college" if inst.kind == "col" else request.POST.get(f"level_{inst.pk}", "bachelor")
                if level not in dict(Application.LEVEL):
                    level = "bachelor"
                program = None
                if prog_id and str(prog_id).isdigit():
                    program = next((p for f in inst.faculties.all() for p in f.programs.all() if p.pk == int(prog_id)), None)
                direction = Direction.objects.filter(pk=dir_id).first() if dir_id and str(dir_id).isdigit() else None
                if program and not direction:
                    direction = program.direction
                app_obj, was_new = Application.objects.get_or_create(
                    user=user, institution=inst,
                    defaults={"program": program, "direction": direction, "level": level})
                created += was_new
            request.session.pop("apply_picks", None)
            messages.success(request, _("Заявок отправлено: %(n)s. Теперь загрузите документы.") % {"n": created})
            return redirect("applications:documents")

    rows = []
    for inst in insts:
        programs = [p for f in inst.faculties.all() for p in f.programs.all() if p.is_published]
        dirs = list(inst.directions.all()) or list(Direction.objects.all())
        rows.append({"inst": inst, "programs": programs, "dirs": dirs})
    return render(request, "applications/apply_details.html", {"rows": rows, "pform": pform, "levels": Application.LEVEL[:3]})


@login_required
@require_POST
def application_withdraw(request, pk):
    app = get_object_or_404(Application, pk=pk, user=request.acting_user)
    app.status = "withdrawn"
    app.save()
    messages.success(request, _("Заявка отозвана."))
    return redirect("applications:applications")


@login_required
def calendar_view(request):
    user = request.acting_user
    months = OrderedDict()
    for d in user_deadlines(user):
        d.days_left = (d.date - date.today()).days
        months.setdefault((d.date.year, d.date.month), []).append(d)
    profile = user.profile
    return render(request, "applications/calendar.html", {
        "months": months, "cab_tab": "calendar", "profile": profile,
        "ics_url": request.build_absolute_uri(f"/cabinet/calendar/{profile.calendar_token}.ics"),
        "has_follow": user.favorite_set.exists() or user.applications.exists(),
    })


def calendar_ics(request, token):
    profile = get_object_or_404(Profile, calendar_token=token)
    body = build_ics(user_deadlines(profile.user), cal_name=_("UniKG: сроки"))
    resp = HttpResponse(body, content_type="text/calendar; charset=utf-8")
    resp["Content-Disposition"] = 'inline; filename="unikg.ics"'
    return resp
