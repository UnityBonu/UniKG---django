from django.contrib import admin

from .models import (CareerOption, CareerQuestion, CityLiving, OptionWeight, PracticeAttempt,
                     PracticeChoice, PracticeQuestion)


@admin.register(CityLiving)
class CityLivingAdmin(admin.ModelAdmin):
    list_display = ("city", "rent_month", "food_month", "transport_month", "other_month", "is_sample")


class OptionInline(admin.TabularInline):
    model = CareerOption
    extra = 0
    fields = ("text_ru", "text_ky", "text_en", "order")
    show_change_link = True


@admin.register(CareerQuestion)
class CareerQuestionAdmin(admin.ModelAdmin):
    list_display = ("text_ru", "order", "is_published")
    list_editable = ("order", "is_published")
    inlines = [OptionInline]


class WeightInline(admin.TabularInline):
    model = OptionWeight
    extra = 1


@admin.register(CareerOption)
class CareerOptionAdmin(admin.ModelAdmin):
    list_display = ("text_ru", "question")
    list_filter = ("question",)
    inlines = [WeightInline]


class ChoiceInline(admin.TabularInline):
    model = PracticeChoice
    extra = 4


@admin.register(PracticeQuestion)
class PracticeQuestionAdmin(admin.ModelAdmin):
    list_display = ("short", "lang", "subject", "is_sample", "is_published")
    list_filter = ("lang", "subject", "is_sample", "is_published")
    list_editable = ("is_published",)
    search_fields = ("text",)
    inlines = [ChoiceInline]

    @admin.display(description="Вопрос")
    def short(self, obj):
        return obj.text[:80]


@admin.register(PracticeAttempt)
class PracticeAttemptAdmin(admin.ModelAdmin):
    list_display = ("user", "question", "is_correct", "created")
    list_filter = ("is_correct",)
