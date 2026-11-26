from django.contrib import admin
from django.utils.html import format_html

from .models import Category, Post


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name_ru", "name_ky", "name_en", "slug", "order")
    list_editable = ("order",)
    prepopulated_fields = {"slug": ("name_en",)}


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ("cover_thumb", "title_ru", "category", "published_at", "is_published")
    list_display_links = ("cover_thumb", "title_ru")
    list_filter = ("category", "is_published")
    list_editable = ("is_published",)
    search_fields = ("title_ru", "title_ky", "title_en", "body_ru")
    prepopulated_fields = {"slug": ("title_en",)}
    date_hierarchy = "published_at"
    fieldsets = (
        ("Основное", {"fields": ("slug", "category", "cover", "published_at", "read_minutes", "is_published")}),
        ("Заголовок", {"fields": ("title_ru", "title_ky", "title_en")}),
        ("Кратко (для карточки)", {"fields": ("excerpt_ru", "excerpt_ky", "excerpt_en")}),
        ("Текст", {"fields": ("body_ru", "body_ky", "body_en")}),
    )

    @admin.display(description="Обложка")
    def cover_thumb(self, obj):
        if not obj.cover:
            return "—"
        return format_html('<img src="{}" style="height:36px;border-radius:6px">', obj.cover.url)
