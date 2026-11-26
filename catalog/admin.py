from django.contrib import admin
from django.utils.html import format_html

from .models import (Achievement, Alumnus, City, Deadline, Direction, Faculty, Institution,
                     InstitutionPhoto, Language, Program, ScoreHistory, Story)


def thumb(image, h=32):
    if not image:
        return "—"
    return format_html('<img src="{}" style="height:{}px;border-radius:6px">', image.url, h)


@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    list_display = ("name_ru", "name_ky", "name_en", "slug", "order")
    list_editable = ("order",)
    prepopulated_fields = {"slug": ("name_en",)}


@admin.register(Language)
class LanguageAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "short")


@admin.register(Direction)
class DirectionAdmin(admin.ModelAdmin):
    list_display = ("name_ru", "name_ky", "name_en", "slug", "order")
    list_editable = ("order",)
    prepopulated_fields = {"slug": ("name_en",)}


class PhotoInline(admin.TabularInline):
    model = InstitutionPhoto
    extra = 1


class AchievementInline(admin.TabularInline):
    model = Achievement
    extra = 1


class AlumnusInline(admin.StackedInline):
    model = Alumnus
    extra = 0


class FacultyInline(admin.TabularInline):
    model = Faculty
    extra = 1
    fields = ("name_ru", "name_ky", "name_en", "order")
    show_change_link = True


class DeadlineInline(admin.TabularInline):
    model = Deadline
    extra = 0
    fields = ("kind", "title_ru", "title_ky", "title_en", "date", "is_published")


@admin.register(Institution)
class InstitutionAdmin(admin.ModelAdmin):
    list_display = ("logo_thumb", "abbr", "name_ru", "kind", "city", "inst_type", "price_text", "is_published", "order")
    list_display_links = ("abbr", "name_ru")
    list_editable = ("is_published", "order")
    list_filter = ("kind", "city", "inst_type", "is_medical", "is_international", "is_published", "has_dormitory")
    search_fields = ("abbr", "name_ru", "name_ky", "name_en", "address")
    prepopulated_fields = {"slug": ("abbr",)}
    filter_horizontal = ("languages", "directions")
    inlines = [FacultyInline, PhotoInline, AchievementInline, AlumnusInline, DeadlineInline]
    actions = ["publish", "unpublish"]
    list_per_page = 40
    fieldsets = (
        ("Основное", {"fields": ("kind", "slug", "abbr", "city", "address", "founded", "is_published", "order")}),
        ("Название", {"fields": ("name_ru", "name_ky", "name_en")}),
        ("Описание", {"fields": ("note_ru", "note_ky", "note_en", "about_ru", "about_ky", "about_en")}),
        ("Свойства", {"fields": ("inst_type", "is_medical", "is_international", "languages", "directions")}),
        ("Деньги и общежитие", {"fields": ("currency", "price_min", "price_max", "has_dormitory", "dorm_price_month")}),
        ("Колледж", {"classes": ("collapse",), "fields": ("study_terms", "warning")}),
        ("Контакты", {"classes": ("collapse",), "fields": ("website", "phone", "email")}),
        ("Картинки", {"fields": ("logo", "cover")}),
    )

    @admin.display(description="Лого")
    def logo_thumb(self, obj):
        return thumb(obj.logo)

    @admin.action(description="Опубликовать выбранные")
    def publish(self, request, queryset):
        queryset.update(is_published=True)

    @admin.action(description="Скрыть выбранные")
    def unpublish(self, request, queryset):
        queryset.update(is_published=False)


class ProgramInline(admin.StackedInline):
    model = Program
    extra = 1
    fieldsets = (
        (None, {"fields": (("name_ru", "name_ky", "name_en"), ("direction", "level", "study_language", "duration"),
                           ("budget_score", "contract_score", "contract_price"), ("is_sample", "is_published", "order"))}),
    )


@admin.register(Faculty)
class FacultyAdmin(admin.ModelAdmin):
    list_display = ("name_ru", "institution", "order")
    list_filter = ("institution",)
    search_fields = ("name_ru", "name_ky", "name_en", "institution__abbr")
    autocomplete_fields = ("institution",)
    inlines = [ProgramInline]


class HistoryInline(admin.TabularInline):
    model = ScoreHistory
    extra = 1


@admin.register(Program)
class ProgramAdmin(admin.ModelAdmin):
    list_display = ("name_ru", "faculty", "direction", "level", "budget_score", "contract_score", "is_sample", "is_published")
    list_filter = ("level", "direction", "is_sample", "is_published", "faculty__institution")
    search_fields = ("name_ru", "name_ky", "name_en", "faculty__name_ru", "faculty__institution__abbr")
    list_editable = ("budget_score", "contract_score", "is_published")
    autocomplete_fields = ("faculty",)
    inlines = [HistoryInline]


@admin.register(Story)
class StoryAdmin(admin.ModelAdmin):
    list_display = ("author_name", "institution", "author_role", "is_approved", "created")
    list_filter = ("is_approved", "author_role", "institution")
    list_editable = ("is_approved",)
    search_fields = ("author_name", "text")
    actions = ["approve"]

    @admin.action(description="Одобрить выбранные")
    def approve(self, request, queryset):
        queryset.update(is_approved=True)


@admin.register(Deadline)
class DeadlineAdmin(admin.ModelAdmin):
    list_display = ("date", "title_ru", "institution", "kind", "is_published")
    list_filter = ("kind", "institution", "is_published")
    list_editable = ("is_published",)
    date_hierarchy = "date"
    search_fields = ("title_ru", "title_ky", "title_en")
