from django.urls import path

from . import views

urlpatterns = [
    path("", views.register_view, {"lang": "ar"}, name="register"),
    path("en/", views.register_view, {"lang": "en"}, name="register_en"),
    path("receipt/<int:pk>/", views.receipt_view, name="receipt"),
    path("login/", views.StaffLoginView.as_view(), name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path("dashboard/repeat/", views.repeat_beneficiaries_view, name="repeat_beneficiaries"),
    path("dashboard/export/", views.export_excel_view, name="export_excel"),
]
