from django.contrib import admin

from .models import FAQ, DocRequirement, Grant, SiteSettings


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    fieldsets = (
        ("Контакты", {"fields": ("contact_email", "contact_phone", "instagram", "telegram", "whatsapp")}),
        ("Главная страница", {"fields": ("hero_image", "hero_dim", "hero_blur")}),
        ("Курс", {"fields": ("usd_rate",)}),
    )

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ("question_ru", "order", "is_published")
    list_editable = ("order", "is_published")
    search_fields = ("question_ru", "question_ky", "question_en")
    fieldsets = (
        ("Вопрос", {"fields": ("question_ru", "question_ky", "question_en")}),
        ("Ответ", {"fields": ("answer_ru", "answer_ky", "answer_en")}),
        ("Показ", {"fields": ("order", "is_published")}),
    )


@admin.register(Grant)
class GrantAdmin(admin.ModelAdmin):
    list_display = ("title_ru", "order", "is_published")
    list_editable = ("order", "is_published")
    fieldsets = (
        ("Название", {"fields": ("title_ru", "title_ky", "title_en")}),
        ("Описание", {"fields": ("description_ru", "description_ky", "description_en")}),
        ("Показ", {"fields": ("link", "order", "is_published")}),
    )


@admin.register(DocRequirement)
class DocRequirementAdmin(admin.ModelAdmin):
    list_display = ("name_ru", "scope", "status_a", "status_b", "order")
    list_editable = ("order", "status_a", "status_b")
    list_filter = ("scope",)
    fieldsets = (
        ("Где показывать", {"fields": ("scope", "order")}),
        ("Название", {"fields": ("name_ru", "name_ky", "name_en")}),
        ("Пояснение", {"fields": ("desc_ru", "desc_ky", "desc_en")}),
        ("Статусы", {"fields": ("status_a", "status_b")}),
    )
