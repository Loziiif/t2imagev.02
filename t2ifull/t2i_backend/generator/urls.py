from django.urls import path
from .views import (
    admin_user_detail,
    admin_users,
    generate_image,
    generation_history,
    login,
    register,
    user_profile,
)

urlpatterns = [
    path("register/", register, name="register"),
    path("login/", login, name="login"),
    path("history/", generation_history, name="generation_history"),
    path("profile/", user_profile, name="user_profile"),
    path("admin/users/", admin_users, name="admin_users"),
    path("admin/users/<int:user_id>/", admin_user_detail, name="admin_user_detail"),
    path("generate/", generate_image, name="generate_image"),
]
