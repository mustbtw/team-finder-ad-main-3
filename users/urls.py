from django.urls import path

from . import views

app_name = "users"

urlpatterns = [
    # Auth
    path("register/", views.register, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),

    # User pages
    path("list/", views.user_list, name="list"),
    path("edit-profile/", views.edit_profile, name="edit-profile"),
    path("change-password/", views.change_password, name="change-password"),
    path("<int:pk>/", views.user_detail, name="detail"),

    # User skill AJAX endpoints
    path("skills/", views.user_skill_autocomplete, name="skill-autocomplete"),
    path("<int:pk>/skills/add/", views.user_skill_add, name="skill-add"),
    path("<int:pk>/skills/<int:skill_id>/remove/", views.user_skill_remove, name="skill-remove"),
]
