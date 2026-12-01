from django.urls import path

from .views import (
    CurrentUserView,
    DashboardView,
    LoadPalletView,
    LoginView,
    LogoutView,
    ShuttleView,
    UnloadPalletView,
    UserDetailView,
    UserListCreateView,
    UserPasswordResetView,
    WarehouseMapView,
    health,
)

urlpatterns = [
    path("health/", health, name="health"),
    path("api/auth/login/", LoginView.as_view(), name="login"),
    path("api/auth/logout/", LogoutView.as_view(), name="logout"),
    path("api/auth/me/", CurrentUserView.as_view(), name="current-user"),
    path("api/warehouse/map/", WarehouseMapView.as_view(), name="warehouse-map"),
    path("api/warehouse/load/", LoadPalletView.as_view(), name="load-pallet"),
    path("api/warehouse/unload/", UnloadPalletView.as_view(), name="unload-pallet"),
    path("api/shuttle/", ShuttleView.as_view(), name="shuttle"),
    path("api/dashboard/", DashboardView.as_view(), name="dashboard"),
    path("api/users/", UserListCreateView.as_view(), name="users"),
    path("api/users/<int:user_id>/", UserDetailView.as_view(), name="user-detail"),
    path(
        "api/users/<int:user_id>/reset-password/",
        UserPasswordResetView.as_view(),
        name="user-password-reset",
    ),
]

