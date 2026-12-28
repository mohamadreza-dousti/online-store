from django.shortcuts import render
from django.db.models import Prefetch
from apps.shop.models import Category, Product, ProductImage


def home(request):
    category_cards = Category.objects.all().order_by("id")

    popular_products = (
        Product.objects
        .select_related("category")
        .prefetch_related(
            Prefetch(
                "images",
                queryset=ProductImage.objects.order_by("sort_order", "id"),
                to_attr="ordered_images"
            )
        )
        .order_by("-sell_count", "-created_at")[:4]
    )

    context = {
        "category_cards": category_cards,
        "popular_products": popular_products,
    }

    return render(request, "core/home.html", context)


def custom_404(request, exception):
    return render(request, "core/errors/404.html", status=404)


def custom_500(request):
    return render(request, "core/errors/500.html", status=500)


def about(request):
    return render(request, "core/about.html")


def contact(request):
    return render(request, "core/contact.html")


def terms(request):
    return render(request, "core/terms.html")


def robots_txt(request):
    return render(
        request,
        "robots.txt",
        content_type="text/plain",
    )