from django.urls import path
from . import views

app_name = "account"

urlpatterns = [
    path("", views.account, name="account"),
    path("address/", views.address, name="address"),
    path("send-otp/", views.send_otp, name="send_otp"),
    path("verify-otp/", views.verify_otp_view, name="verify_otp"),
    path("logout/", views.logout_view, name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("orders/", views.orders, name="orders"),
    path(
        "orders/<uuid:order_number>/",
        views.order_detail,
        name="order_detail"
    ),
    path(
        "orders/<uuid:order_number>/delete/",
        views.order_delete,
        name="order_delete"
    ),
    path(
        "profile/edit/",
        views.profile_edit,
        name="profile_edit"
    ),
]