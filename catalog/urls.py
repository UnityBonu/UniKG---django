from django.urls import path

from . import views

app_name = "catalog"

urlpatterns = [
    path("universities/", views.institution_list, {"kind": "uni"}, name="universities"),
    path("universities/<slug:slug>/", views.institution_detail, {"kind": "uni"}, name="university"),
    path("colleges/", views.institution_list, {"kind": "col"}, name="colleges"),
    path("colleges/<slug:slug>/", views.institution_detail, {"kind": "col"}, name="college"),
    path("programs/", views.programs, name="programs"),
    path("compare/", views.compare, name="compare"),
    path("story/<slug:slug>/", views.story_create, name="story_create"),
]
