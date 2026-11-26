import re

from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User

from django.utils.translation import gettext_lazy as _

from .models import Profile


def normalize_contact(value):
    value = (value or "").strip()
    if "@" in value:
        return value.lower()
    digits = re.sub(r"[^\d]", "", value)
    return ("+" + digits) if digits else value.lower()


class LoginForm(AuthenticationForm):
    def clean_username(self):
        return normalize_contact(self.cleaned_data.get("username"))


class RegisterForm(forms.Form):
    ROLES = [("student", _("Абитуриент")), ("agent", _("Агент / консультант")), ("parent", _("Родитель"))]

    role = forms.ChoiceField(choices=ROLES, initial="student")
    full_name = forms.CharField(max_length=150)
    contact = forms.CharField(max_length=150, label=_("Email или телефон"))
    password1 = forms.CharField(widget=forms.PasswordInput, min_length=6)
    agree = forms.BooleanField(required=True)

    def clean_contact(self):
        contact = normalize_contact(self.cleaned_data["contact"])
        if "@" in contact:
            if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", contact):
                raise forms.ValidationError(_("Некорректный email."))
        elif not re.match(r"^\+\d{9,15}$", contact):
            raise forms.ValidationError(_("Введите email или телефон (например +996 700 123 456)."))
        if User.objects.filter(username=contact).exists():
            raise forms.ValidationError(_("Такой аккаунт уже есть — войдите."))
        return contact

    def clean_password1(self):
        pw = self.cleaned_data["password1"]
        password_validation.validate_password(pw)
        return pw

    def save(self):
        d = self.cleaned_data
        contact = d["contact"]
        user = User.objects.create_user(
            username=contact, email=contact if "@" in contact else "", password=d["password1"])
        profile = user.profile
        profile.full_name = d["full_name"]
        profile.role = d["role"]
        if "@" not in contact:
            profile.phone = contact
        profile.save()
        return user


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["full_name", "country", "school", "phone", "ort_score",
                  "notify_email", "notify_telegram", "telegram_chat_id"]

    def clean_ort_score(self):
        v = self.cleaned_data.get("ort_score")
        if v is not None and not (60 <= v <= 245):
            raise forms.ValidationError(_("Балл ОРТ — от 60 до 245."))
        return v


class BasicsForm(forms.ModelForm):

    class Meta:
        model = Profile
        fields = ["full_name", "country", "school"]


class ClientForm(forms.Form):
    full_name = forms.CharField(max_length=150)
    phone = forms.CharField(max_length=40, required=False)
    country = forms.ChoiceField(choices=Profile.COUNTRIES, initial="KG")
    school = forms.CharField(max_length=200, required=False)
