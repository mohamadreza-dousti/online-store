from django.urls import path
from . import views

app_name = "shop"

urlpatterns = [
    path("", views.shop, name="shop"),
    path("product/<slug:slug>/", views.product_detail, name="product_detail"),
    path("cart/", views.cart, name="cart"),
    path("checkout/", views.checkout, name="checkout"),
    path("payment_result/", views.payment_result, name="payment_result"),
    path(
        "payment/<uuid:order_number>/",
        views.start_payment,
        name="payment_start",
    ),
    path(
        "cart/add/<int:product_id>/",
        views.add_to_cart,
        name="add_to_cart",
    ),
    path(
        "cart/update/<int:item_id>/",
        views.update_cart_item,
        name="update_cart_item",
    ),

    path(
        "cart/remove/<int:item_id>/",
        views.remove_cart_item,
        name="remove_cart_item",
    ),
    
    path("<slug:slug>/", views.category_detail, name="category_detail"),
]