from django.urls import path

from . import views

app_name = "tools"

urlpatterns = [
    path("", views.hub, name="hub"),
    path("match/", views.match, name="match"),
    path("career/", views.career, name="career"),
    path("cost/", views.cost, name="cost"),
    path("prep/", views.prep, name="prep"),
    path("prep/check/", views.prep_check, name="prep_check"),
    path("prep/mistakes/", views.prep_mistakes, name="prep_mistakes"),
]
