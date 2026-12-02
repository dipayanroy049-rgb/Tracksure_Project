
from django.urls import path
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static

from . import views


urlpatterns = [

    # Authentication
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="registration/login.html",
            redirect_authenticated_user=True
        ),
        name="login"
    ),

    path("signup/", views.signup, name="signup"),
    path("logout/", views.logout_view, name="logout"),

    # Dashboard
    path("", views.home, name="home"),

    # Shipment tracking
    path("shipment-status/", views.report, name="report"),
    path("report-missing-shipment/", views.claim, name="claim"),

    # Admin reports
    path("reports/", views.shipment_list, name="shipment_list"),

    # Customer reports
    path("my-reports/", views.my_reports, name="my_reports"),

    # Shipment details, edit and delete
    path(
        "reports/<int:pk>/",
        views.shipment_detail,
        name="shipment_detail"
    ),

    path(
        "reports/<int:pk>/edit/",
        views.shipment_update,
        name="shipment_update"
    ),

    path(
        "reports/<int:pk>/delete/",
        views.shipment_delete,
        name="shipment_delete"
    ),

    # User profile
    path("profile/", views.profile, name="profile"),

    # Super Admin user management
    path("users/", views.user_list, name="user_list"),

    path(
        "users/<int:pk>/",
        views.user_detail,
        name="user_detail"
    ),
]


# Serve uploaded profile images during development
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
