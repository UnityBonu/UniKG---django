from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("", views.auth_view, name="auth"),
    path("logout/", views.logout_view, name="logout"),
    path("profile/", views.profile_view, name="profile"),
    path("profile/regen-code/", views.regen_code, name="regen_code"),
    path("favorite/<slug:slug>/", views.favorite_toggle, name="favorite"),
    path("parent/", views.parent_view, name="parent"),
    path("parent/add/", views.parent_add, name="parent_add"),
    path("parent/unlink/<int:pk>/", views.parent_unlink, name="parent_unlink"),
    path("agent/", views.agent_view, name="agent"),
    path("agent/switch/<int:pk>/", views.agent_switch, name="agent_switch"),
    path("agent/stop/", views.agent_stop, name="agent_stop"),
]
