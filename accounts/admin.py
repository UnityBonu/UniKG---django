from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User

from .models import Favorite, ParentLink, Profile


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    fk_name = "user"
    fields = ("role", "full_name", "country", "school", "phone", "ort_score", "managed_by",
              "notify_email", "notify_telegram", "telegram_chat_id")
    autocomplete_fields = ("managed_by",)


class UserAdmin(BaseUserAdmin):
    inlines = [ProfileInline]
    list_display = ("username", "email", "profile_name", "profile_role", "is_staff", "date_joined")
    search_fields = ("username", "email", "profile__full_name", "profile__phone")
    list_filter = BaseUserAdmin.list_filter + ("profile__role",)

    def get_inline_instances(self, request, obj=None):

        return super().get_inline_instances(request, obj) if obj else []

    @admin.display(description="Имя")
    def profile_name(self, obj):
        return obj.profile.full_name

    @admin.display(description="Роль")
    def profile_role(self, obj):
        return obj.profile.get_role_display()


admin.site.unregister(User)
admin.site.register(User, UserAdmin)


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ("user", "institution", "created")


@admin.register(ParentLink)
class ParentLinkAdmin(admin.ModelAdmin):
    list_display = ("parent", "student", "created")
