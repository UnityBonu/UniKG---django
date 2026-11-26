from django.urls import path

from . import views

app_name = "applications"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("applications/", views.my_applications, name="applications"),
    path("applications/<int:pk>/withdraw/", views.application_withdraw, name="withdraw"),
    path("documents/", views.my_documents, name="documents"),
    path("apply/", views.apply_pick, name="apply_pick"),
    path("apply/details/", views.apply_details, name="apply_details"),
    path("calendar/", views.calendar_view, name="calendar"),
    path("calendar/<str:token>.ics", views.calendar_ics, name="calendar_ics"),
]
