import uuid

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from applications.models import Application
from applications.services import missing_docs_for
from django.utils.translation import gettext_lazy as _

from catalog.models import Institution

from .forms import ClientForm, LoginForm, ProfileForm, RegisterForm
from .models import Favorite, ParentLink, Profile, new_share_code

BACKEND = "django.contrib.auth.backends.ModelBackend"


def _next_url(request, default):
    nxt = request.POST.get("next") or request.GET.get("next") or ""
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return nxt
    return default


def _home_for(user):
    role = user.profile.role
    if role == "agent":
        return "accounts:agent"
    if role == "parent":
        return "accounts:parent"
    return "applications:dashboard"


def auth_view(request):
    if request.user.is_authenticated:
        return redirect(_home_for(request.user))
    mode = "in" if request.GET.get("mode") == "in" else "up"
    login_form = LoginForm(request)
    reg_form = RegisterForm()
    if request.method == "POST":
        if request.POST.get("action") == "in":
            mode = "in"
            login_form = LoginForm(request, data=request.POST)
            if login_form.is_valid():
                user = login_form.get_user()
                login(request, user)
                return redirect(_next_url(request, _home_for(user)))
        else:
            mode = "up"
            reg_form = RegisterForm(request.POST)
            if reg_form.is_valid():
                user = reg_form.save()
                login(request, user, backend=BACKEND)
                return redirect(_next_url(request, _home_for(user)))
    return render(request, "accounts/auth.html", {
        "mode": mode, "login_form": login_form, "reg_form": reg_form, "next": request.GET.get("next", ""),
    })


@require_POST
def logout_view(request):
    logout(request)
    return redirect("core:home")


@login_required
def profile_view(request):
    user = request.acting_user
    profile = user.profile
    form = ProfileForm(request.POST or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, _("Сохранено."))
        return redirect("accounts:profile")
    parents = ParentLink.objects.filter(student=user).select_related("parent__profile")
    return render(request, "accounts/profile.html", {
        "form": form, "profile": profile, "parents": parents, "cab_tab": "profile",
        "cal_url": request.build_absolute_uri(f"/cabinet/calendar/{profile.calendar_token}.ics"),
    })


@login_required
@require_POST
def regen_code(request):
    profile = request.acting_user.profile
    profile.share_code = new_share_code()
    profile.save(update_fields=["share_code"])
    ParentLink.objects.filter(student=request.acting_user).delete()
    messages.success(request, _("Создан новый код, прежние связи удалены."))
    return redirect("accounts:profile")


@login_required
@require_POST
def favorite_toggle(request, slug):
    inst = get_object_or_404(Institution, slug=slug)
    fav, created = Favorite.objects.get_or_create(user=request.acting_user, institution=inst)
    if not created:
        fav.delete()
    return redirect(_next_url(request, inst.get_absolute_url()))


@login_required
def parent_view(request):
    links = ParentLink.objects.filter(parent=request.user).select_related("student__profile")
    rows = []
    for link in links:
        apps = Application.objects.filter(user=link.student).select_related("institution", "program")
        rows.append({"link": link, "student": link.student, "apps": apps,
                     "missing": len(missing_docs_for(link.student))})
    return render(request, "accounts/parent.html", {"rows": rows})


@login_required
@require_POST
def parent_add(request):
    code = request.POST.get("code", "").strip().upper()
    student_profile = Profile.objects.filter(share_code=code).select_related("user").first()
    if not code or not student_profile or student_profile.user_id == request.user.pk:
        messages.error(request, _("Код не найден."))
    else:
        ParentLink.objects.get_or_create(parent=request.user, student=student_profile.user)
        messages.success(request, _("Подключено: теперь вы видите статусы заявок ученика."))
    return redirect("accounts:parent")


@login_required
@require_POST
def parent_unlink(request, pk):
    link = get_object_or_404(ParentLink, pk=pk)
    if request.user.pk in (link.parent_id, link.student_id) or request.acting_user.pk == link.student_id:
        link.delete()
        messages.success(request, _("Связь удалена."))
    back = request.POST.get("back", "")
    if back and url_has_allowed_host_and_scheme(back, allowed_hosts={request.get_host()}):
        return redirect(back)
    return redirect("accounts:parent")


def _agent_only(request):
    return request.user.is_authenticated and request.user.profile.role == "agent"


@login_required
def agent_view(request):
    if not _agent_only(request):
        messages.error(request, _("Этот раздел только для агентов."))
        return redirect("applications:dashboard")
    form = ClientForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        user = User.objects.create_user(username=f"client-{uuid.uuid4().hex[:12]}")
        user.set_unusable_password()
        user.save()
        p = user.profile
        p.role, p.managed_by = "student", request.user
        p.full_name, p.phone, p.country, p.school = d["full_name"], d["phone"], d["country"], d["school"]
        p.save()
        messages.success(request, _("Клиент добавлен."))
        return redirect("accounts:agent")
    clients = (User.objects.filter(profile__managed_by=request.user)
               .select_related("profile").order_by("-date_joined"))
    return render(request, "accounts/agent.html", {"form": form, "clients": clients})


@login_required
@require_POST
def agent_switch(request, pk):
    if not _agent_only(request):
        return redirect("applications:dashboard")
    client = get_object_or_404(User, pk=pk, profile__managed_by=request.user)
    request.session["acting_as"] = client.pk
    return redirect("applications:dashboard")


@login_required
@require_POST
def agent_stop(request):
    request.session.pop("acting_as", None)
    return redirect("accounts:agent")
