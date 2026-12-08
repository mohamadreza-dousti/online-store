from django.urls import path
from . import views

app_name = "shop"

urlpatterns = [
    path("", views.shop, name="shop"),
    path("product/", views.product_detail, name="product_detail"),
]