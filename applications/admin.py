import csv

from django.contrib import admin
from django.http import HttpResponse
from django.utils.html import format_html

from .models import Application, UserDocument


def _set_status(status, label):
    @admin.action(description=f"Статус → {label}")
    def action(modeladmin, request, queryset):
        for app in queryset:
            app.status = status
            app.save()
    action.__name__ = f"set_{status}"
    return action


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("student", "institution", "program", "level", "status", "created")
    list_filter = ("status", "level", "institution", "created")
    search_fields = ("user__profile__full_name", "user__username", "institution__abbr", "institution__name_ru")
    autocomplete_fields = ("institution", "program")
    readonly_fields = ("student_docs",)
    list_select_related = ("user__profile", "institution", "program")
    date_hierarchy = "created"
    actions = [_set_status(k, v) for k, v in Application.STATUS] + ["export_csv"]
    fields = ("user", "institution", "program", "direction", "level", "status", "comment", "student_docs")

    @admin.display(description="Абитуриент")
    def student(self, obj):
        return obj.user.profile.full_name or obj.user.get_username()

    @admin.display(description="Документы абитуриента")
    def student_docs(self, obj):
        if not obj.pk:
            return "—"
        docs = UserDocument.objects.filter(user=obj.user)
        if not docs:
            return "Документ не загружен"
        parts = [format_html('<a href="{}" target="_blank">{}</a>{}', d.file.url, d.get_kind_display(),
                             " (!)" if d.quality_note else "") for d in docs]
        return format_html("<br>".join(["{}"] * len(parts)), *parts)

    @admin.action(description="Экспорт в CSV")
    def export_csv(self, request, queryset):
        resp = HttpResponse(content_type="text/csv; charset=utf-8")
        resp["Content-Disposition"] = 'attachment; filename="applications.csv"'
        resp.write("﻿")
        w = csv.writer(resp)
        w.writerow(["Абитуриент", "Телефон", "Email", "Вуз", "Специальность", "Уровень", "Статус", "Подано"])
        for a in queryset.select_related("user__profile", "institution", "program"):
            p = a.user.profile
            w.writerow([p.full_name, p.phone, a.user.email, a.institution.name_ru,
                        a.program.name_ru if a.program else "", a.get_level_display(),
                        a.get_status_display(), a.created.strftime("%Y-%m-%d")])
        return resp


@admin.register(UserDocument)
class UserDocumentAdmin(admin.ModelAdmin):
    list_display = ("user", "kind", "original_name", "size", "has_warning", "uploaded")
    list_filter = ("kind",)
    search_fields = ("user__profile__full_name", "user__username", "original_name")

    @admin.display(description="Качество", boolean=True)
    def has_warning(self, obj):
        return not bool(obj.quality_note)
