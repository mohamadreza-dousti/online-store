from django.shortcuts import render, get_object_or_404
from .models import Product, ProductImage, Review, Category
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.shortcuts import redirect
from .models import Cart, CartItem, Color
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Prefetch, Q
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from apps.account.models import Address
import requests
from django.conf import settings
from django.urls import reverse
import requests
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from .models import Order, OrderItem, Payment


def shop(request):
    categories = Category.objects.all()

    selected_slug = request.GET.get("category")
    selected_category = None
    search_query = request.GET.get("q", "").strip()

    products = Product.objects.all()

    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )

    if selected_slug and selected_slug != "all":
        selected_category = get_object_or_404(
            Category,
            slug=selected_slug
        )

        if selected_category.parent is None:
            category_ids = [
                selected_category.id,
                *selected_category.children.values_list("id", flat=True)
            ]
        else:
            category_ids = [selected_category.id]

        products = products.filter(category_id__in=category_ids)

    products = products.prefetch_related(
        "images",
        "colors"
    ).order_by("-created_at")

    paginator = Paginator(products, 8)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "products": page_obj,
        "page_obj": page_obj,
        "categories": categories,
        "selected_category": selected_category,
        "search_query": search_query,
        "is_filtered": bool(search_query or selected_category),
    }

    return render(request, "shop/shop.html", context)


def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects
        .select_related("category", "category__parent")
        .prefetch_related(
            "colors",
            Prefetch(
                "images",
                queryset=ProductImage.objects.order_by("sort_order", "id"),
                to_attr="ordered_images",
            ),
        )
        .annotate(
            average_rating=Avg(
                "reviews__rating",
                filter=Q(reviews__status=Review.Status.PUBLISHED),
            ),
            reviews_count=Count(
                "reviews",
                filter=Q(reviews__status=Review.Status.PUBLISHED),
            ),
        ),
        slug=slug,
    )

    has_purchased = False
    has_reviewed = False

    if request.user.is_authenticated:

        has_purchased = OrderItem.objects.filter(
            product=product,
            order__user=request.user,
            order__payment_status=Order.PaymentStatus.PAID,
        ).exclude(
            order__status=Order.Status.CANCELLED
        ).exists()

        has_reviewed = Review.objects.filter(
            user=request.user,
            product=product,
        ).exists()

    can_review = has_purchased and not has_reviewed

    if request.method == "POST" and request.POST.get("action") == "submit_review":

        if not request.user.is_authenticated:
            messages.error(
                request,
                "برای ثبت نظر ابتدا وارد حساب کاربری خود شوید."
            )

        elif not has_purchased:
            messages.error(
                request,
                "فقط خریداران این محصول امکان ثبت نظر دارند."
            )

        elif has_reviewed:
            messages.error(
                request,
                "شما قبلاً برای این محصول نظر ثبت کرده‌اید."
            )

        else:
            rating = request.POST.get("rating")
            comment = request.POST.get("comment", "").strip()

            try:
                rating = int(rating)
            except (TypeError, ValueError):
                rating = 0

            if rating < 1 or rating > 5:
                messages.error(
                    request,
                    "لطفاً امتیاز محصول را انتخاب کنید."
                )

            else:
                try:
                    with transaction.atomic():
                        Review.objects.create(
                            user=request.user,
                            product=product,
                            rating=rating,
                            comment=comment,
                        )

                    messages.success(
                        request,
                        "نظر شما با موفقیت ثبت شد."
                    )

                except IntegrityError:
                    messages.error(
                        request,
                        "شما قبلاً برای این محصول نظر ثبت کرده‌اید."
                    )

        return redirect("shop:product_detail", slug=slug)

    reviews = (
        Review.objects
        .filter(
            product=product,
            status=Review.Status.PUBLISHED,
        )
        .select_related("user")
        .order_by("-created_at")
    )

    related_products = Product.objects.filter(
        category=product.category
    ).exclude(
        id=product.id
    ).prefetch_related(
        "images",
        "colors",
    )

    context = {
        "product": product,
        "reviews": reviews,
        "related_products": related_products,
        "can_review": can_review,
        "has_reviewed": has_reviewed,
        "has_purchased": has_purchased,
    }

    return render(request, "shop/product_detail.html", context)

def category_detail(request, slug):
    category = get_object_or_404(Category, slug=slug)

    if category.parent is None:
        categories = [category, *category.children.all()]
    else:
        categories = [category]

    products = (
        Product.objects
        .filter(category__in=categories)
        .select_related("category")
        .prefetch_related("images", "colors")
        .order_by("-created_at")
    )

    paginator = Paginator(products, 8)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "category": category,
        "products": page_obj.object_list,
        "page_obj": page_obj,
        "is_paginated": page_obj.has_other_pages(),
    }

    return render(
        request,
        "shop/category_detail.html",
        context,
    )

def cart(request):
    if request.user.is_authenticated:
        cart_obj = Cart.objects.filter(
            user=request.user,
            status=Cart.Status.ACTIVE,
        ).prefetch_related(
            "items__product__images",
            "items__color",
        ).first()

    else:
        session_key = request.session.session_key
        cart_obj = None

        if session_key:
            cart_obj = Cart.objects.filter(
                session_key=session_key,
                user=None,
                status=Cart.Status.ACTIVE,
            ).prefetch_related(
                "items__product__images",
                "items__color",
            ).first()

    cart_items = list(cart_obj.items.all()) if cart_obj else []

    subtotal = 0
    total_quantity = 0

    for item in cart_items:
        item.line_total = item.product.price * item.quantity

        subtotal += item.line_total
        total_quantity += item.quantity

    return render(request, "shop/cart.html", {
        "cart": cart_obj,
        "cart_items": cart_items,
        "subtotal": subtotal,
        "total_quantity": total_quantity,
    })



from decimal import Decimal

from django.contrib import messages
from django.db import transaction
from django.shortcuts import render, redirect



@login_required(login_url="/account/")
def checkout(request):
    cart = get_active_cart(request)

    if not cart or not cart.items.exists():
        return redirect("shop:cart")

    addresses = Address.objects.filter(
        user=request.user
    ).order_by("-is_default", "-created_at")

    if request.method == "POST":
        action = request.POST.get("action")

        if action != "create_order":
            address_id = request.POST.get("address_id")

            selected_address = addresses.filter(
                id=address_id
            ).first()

            if selected_address:
                request.session["selected_address"] = selected_address.id
                request.session.modified = True

            return redirect("shop:checkout")

        try:
            with transaction.atomic():
                locked_cart = Cart.objects.select_for_update().filter(
                    id=cart.id,
                    user=request.user,
                    status=Cart.Status.ACTIVE,
                ).first()

                if not locked_cart:
                    raise ValueError("سبد خرید معتبر نیست.")

                cart_items = list(
                    locked_cart.items.select_related(
                        "product",
                        "color",
                    )
                )

                if not cart_items:
                    raise ValueError("سبد خرید شما خالی است.")

                selected_address_id = request.session.get(
                    "selected_address"
                )

                selected_address = addresses.filter(
                    id=selected_address_id
                ).first()

                if not selected_address:
                    raise ValueError(
                        "لطفاً ابتدا یک آدرس معتبر انتخاب کنید."
                    )

                existing_order = (
                    Order.objects
                    .select_for_update()
                    .filter(cart=locked_cart)
                    .first()
                )

                if existing_order:
                    if (
                        existing_order.payment_status
                        == Order.PaymentStatus.PAID
                        or existing_order.status
                        == Order.Status.CANCELLED
                    ):
                        raise ValueError(
                            "این سفارش قابل پرداخت مجدد نیست."
                        )

                    order = existing_order

                else:
                    subtotal = sum(
                        (
                            item.product.price * item.quantity
                            for item in cart_items
                        ),
                        Decimal("0"),
                    )

                    if selected_address.city.strip() == "تهران":
                        shipping_cost = Decimal("120000")
                    else:
                        shipping_cost = Decimal("170000")

                    discount_amount = Decimal("0")

                    total_amount = (
                        subtotal
                        + shipping_cost
                        - discount_amount
                    )

                    order = Order.objects.create(
                        cart=locked_cart,
                        user=request.user,
                        address=selected_address,

                        recipient_name=selected_address.recipient_name,
                        recipient_phone=selected_address.recipient_phone,

                        province=selected_address.province,
                        city=selected_address.city,
                        postal_code=selected_address.postal_code,
                        full_address=selected_address.full_address,

                        subtotal=subtotal,
                        shipping_cost=shipping_cost,
                        discount_amount=discount_amount,
                        total_amount=total_amount,

                        status=Order.Status.PENDING_PAYMENT,
                    )

                    order_items = []

                    for item in cart_items:
                        unit_price = item.product.price

                        order_items.append(
                            OrderItem(
                                order=order,
                                product=item.product,
                                color=item.color,
                                product_name=item.product.name,
                                color_name=(
                                    item.color.name
                                    if item.color
                                    else ""
                                ),
                                unit_price=unit_price,
                                quantity=item.quantity,
                                total_price=unit_price * item.quantity,
                            )
                        )

                    OrderItem.objects.bulk_create(order_items)

            request.session.pop("selected_address", None)

            messages.success(
                request,
                "سفارش شما با موفقیت ثبت شد."
            )

            return redirect(
                "shop:payment_start",
                order_number=order.order_number,
            )

        except ValueError as error:
            messages.error(request, str(error))
            return redirect("shop:checkout")

    selected_address_id = request.session.get("selected_address")

    selected_address = addresses.filter(
        id=selected_address_id
    ).first()

    if not selected_address:
        selected_address = addresses.filter(
            is_default=True
        ).first()

    if not selected_address:
        selected_address = addresses.first()

    if selected_address:
        request.session["selected_address"] = selected_address.id

    cart_items = cart.items.select_related(
        "product",
        "color",
    ).prefetch_related(
        "product__images"
    )

    totals = get_cart_totals(cart)

    shipping_cost = None

    if selected_address:
        if selected_address.city.strip() == "تهران":
            shipping_cost = 120000
        else:
            shipping_cost = 170000

    total_price = None

    if shipping_cost is not None:
        total_price = totals["subtotal"] + shipping_cost

    context = {
        "cart": cart,
        "cart_items": cart_items,
        "subtotal": totals["subtotal"],
        "total_quantity": totals["total_quantity"],
        "selected_address": selected_address,
        "addresses": addresses,
        "shipping_cost": shipping_cost,
        "total_price": total_price,
    }

    return render(request, "shop/checkout.html", context)



def payment_result(request):

    authority = request.GET.get("Authority")
    status = request.GET.get("Status")

    if not authority:
        return render(
            request,
            "shop/payment_result.html",
            {
                "success": False,
                "message": "اطلاعات پرداخت معتبر نیست.",
            },
        )

    payment = Payment.objects.select_related("order").filter(
        authority=authority,
        gateway=Payment.Gateway.ZARINPAL,
    ).first()

    if not payment:
        return render(
            request,
            "shop/payment_result.html",
            {
                "success": False,
                "message": "تراکنش موردنظر پیدا نشد.",
            },
        )

    order = payment.order

    if payment.status == Payment.Status.SUCCESSFUL:
        with transaction.atomic():
            locked_payment = Payment.objects.select_for_update().get(
                pk=payment.pk
            )

            locked_order = Order.objects.select_for_update().get(
                pk=locked_payment.order_id
            )

            if (
                locked_order.payment_status == Order.PaymentStatus.PAID
                and locked_order.cart_id
            ):
                Cart.objects.filter(
                    pk=locked_order.cart_id,
                    status=Cart.Status.ACTIVE,
                ).update(
                    status=Cart.Status.CONVERTED
                )

        return render(
            request,
            "shop/payment_result.html",
            {
                "success": True,
                "message": "پرداخت سفارش شما قبلاً با موفقیت تأیید شده است.",
                "order": locked_order,
                "payment": locked_payment,
            },
        )


    if status != "OK":

        with transaction.atomic():

            locked_payment = Payment.objects.select_for_update().get(
                pk=payment.pk
            )

            locked_order = Order.objects.select_for_update().get(
                pk=locked_payment.order_id
            )

            if locked_payment.status != Payment.Status.SUCCESSFUL:

                locked_payment.status = Payment.Status.FAILED
                locked_payment.save(
                    update_fields=["status", "updated_at"]
                )

                if locked_order.payment_status != Order.PaymentStatus.PAID:
                    locked_order.payment_status = Order.PaymentStatus.FAILED
                    locked_order.save(
                        update_fields=["payment_status", "updated_at"]
                    )

        return render(
            request,
            "shop/payment_result.html",
            {
                "success": False,
                "message": "پرداخت توسط شما لغو شد یا ناموفق بود.",
                "order": order,
                "payment": payment,
            },
        )

    merchant_id = settings.ZARINPAL_MERCHANT_ID

    if not merchant_id:
        return render(
            request,
            "shop/payment_result.html",
            {
                "success": False,
                "message": "تنظیمات درگاه پرداخت کامل نیست.",
                "order": order,
            },
        )

    if settings.ZARINPAL_SANDBOX:
        verify_url = (
            "https://sandbox.zarinpal.com/pg/v4/payment/verify.json"
        )
    else:
        verify_url = (
            "https://api.zarinpal.com/pg/v4/payment/verify.json"
        )

    payload = {
        "merchant_id": merchant_id,
        "amount": int(payment.amount) * 10,
        "authority": payment.authority,
    }

    try:
        response = requests.post(
            verify_url,
            json=payload,
            timeout=20
        )

        print("VERIFY HTTP STATUS:", response.status_code)
        print("VERIFY RESPONSE:", response.text)

        result = response.json()

        print("VERIFY ERRORS:", result.get("errors"))

    except (requests.RequestException, ValueError):

        return render(
            request,
            "shop/payment_result.html",
            {
                "success": False,
                "message": (
                    "ارتباط با درگاه برای تأیید پرداخت برقرار نشد. "
                    "وضعیت پرداخت هنوز قطعی نیست."
                ),
                "order": order,
            },
        )

    data = result.get("data") or {}
    verify_code = data.get("code")

    if verify_code not in (100, 101):

        with transaction.atomic():

            locked_payment = Payment.objects.select_for_update().get(
                pk=payment.pk
            )

            locked_order = Order.objects.select_for_update().get(
                pk=locked_payment.order_id
            )

            if locked_payment.status != Payment.Status.SUCCESSFUL:

                locked_payment.status = Payment.Status.FAILED
                locked_payment.save(
                    update_fields=["status", "updated_at"]
                )

                if locked_order.payment_status != Order.PaymentStatus.PAID:
                    locked_order.payment_status = Order.PaymentStatus.FAILED
                    locked_order.save(
                        update_fields=["payment_status", "updated_at"]
                    )

        return render(
            request,
            "shop/payment_result.html",
            {
                "success": False,
                "message": "پرداخت تأیید نشد. در صورت کسر وجه، با پشتیبانی تماس بگیرید.",
                "order": order,
            },
        )

    with transaction.atomic():
        locked_payment = Payment.objects.select_for_update().get(
            pk=payment.pk
        )

        locked_order = Order.objects.select_for_update().get(
            pk=locked_payment.order_id
        )

        if locked_payment.status != Payment.Status.SUCCESSFUL:
            ref_id = data.get("ref_id")
            if ref_id is None:
                return render(
                    request,
                    "shop/payment_result.html",
                    {
                        "success": False,
                        "message": "کد رهگیری پرداخت دریافت نشد.",
                        "order": locked_order,
                    },
                )

            locked_payment.status = Payment.Status.SUCCESSFUL
            locked_payment.transaction_id = str(ref_id)
            locked_payment.tracking_code = str(ref_id)
            locked_payment.paid_at = timezone.now()

            locked_payment.save(
                update_fields=[
                    "status",
                    "transaction_id",
                    "tracking_code",
                    "paid_at",
                    "updated_at",
                ]
            )

            if locked_order.payment_status != Order.PaymentStatus.PAID:
                locked_order.payment_status = Order.PaymentStatus.PAID
                locked_order.status = Order.Status.IN_PROGRESS

                locked_order.save(
                    update_fields=[
                        "payment_status",
                        "status",
                        "updated_at",
                    ]
                )

                for item in locked_order.items.select_related("product"):

                    if item.product_id:
                        Product.objects.filter(
                            pk=item.product_id
                        ).update(
                            sell_count=F("sell_count") + item.quantity
                        )

            if (
                locked_order.payment_status == Order.PaymentStatus.PAID
                and locked_order.cart_id
            ):
                Cart.objects.filter(
                    pk=locked_order.cart_id,
                    status=Cart.Status.ACTIVE,
                ).update(
                    status=Cart.Status.CONVERTED
                )
        locked_order.refresh_from_db()
        locked_payment.refresh_from_db()

    return render(
        request,
        "shop/payment_result.html",
        {
            "success": True,
            "message": "پرداخت شما با موفقیت انجام شد.",
            "order": locked_order,
            "payment": locked_payment,
        },
    )


@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 1

    quantity = max(1, min(quantity, 99))

    color_id = request.POST.get("color")
    color = None

    if product.colors.exists():
        if not color_id:
            return JsonResponse(
                {"message": "لطفاً رنگ محصول را انتخاب کنید."},
                status=400,
            )

        color = get_object_or_404(
            Color,
            id=color_id,
            products=product,
        )

    if request.user.is_authenticated:
        cart, created = Cart.objects.get_or_create(
            user=request.user,
            status=Cart.Status.ACTIVE,
            defaults={"session_key": None},
        )
    else:
        if not request.session.session_key:
            request.session.create()

        cart, created = Cart.objects.get_or_create(
            session_key=request.session.session_key,
            user=None,
            status=Cart.Status.ACTIVE,
        )

    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        color=color,
        defaults={"quantity": quantity},
    )

    if not created:
        cart_item.quantity += quantity
        cart_item.save(update_fields=["quantity", "updated_at"])

    cart_count = sum(
        item.quantity for item in cart.items.all()
    )

    return JsonResponse({
        "success": True,
        "message": "محصول با موفقیت به سبد خرید اضافه شد.",
        "cart_count": cart_count,
    })

def get_active_cart(request):
    if request.user.is_authenticated:
        return Cart.objects.filter(
            user=request.user,
            status=Cart.Status.ACTIVE,
        ).first()

    session_key = request.session.session_key

    if not session_key:
        return None

    return Cart.objects.filter(
        session_key=session_key,
        user=None,
        status=Cart.Status.ACTIVE,
    ).first()


def get_cart_totals(cart):
    if not cart:
        return {
            "subtotal": 0,
            "total_quantity": 0,
            "cart_count": 0,
        }

    items = cart.items.select_related("product")

    subtotal = sum(
        item.product.price * item.quantity
        for item in items
    )

    total_quantity = sum(
        item.quantity for item in items
    )

    return {
        "subtotal": subtotal,
        "total_quantity": total_quantity,
        "cart_count": total_quantity,
    }


@require_POST
def update_cart_item(request, item_id):
    cart = get_active_cart(request)

    if not cart:
        return JsonResponse({
            "success": False,
            "message": "سبد خرید پیدا نشد.",
        }, status=404)

    item = get_object_or_404(
        CartItem,
        id=item_id,
        cart=cart,
    )

    try:
        quantity = int(request.POST.get("quantity"))
    except (TypeError, ValueError):
        return JsonResponse({
            "success": False,
            "message": "تعداد واردشده معتبر نیست.",
        }, status=400)

    if not 1 <= quantity <= 99:
        return JsonResponse({
            "success": False,
            "message": "تعداد باید بین ۱ تا ۹۹ باشد.",
        }, status=400)

    item.quantity = quantity
    item.save(update_fields=["quantity", "updated_at"])

    return JsonResponse({
        "success": True,
        "quantity": quantity,
        "line_total": item.product.price * quantity,
        **get_cart_totals(cart),
    })


@require_POST
def remove_cart_item(request, item_id):
    cart = get_active_cart(request)

    if not cart:
        return JsonResponse({
            "success": False,
            "message": "سبد خرید پیدا نشد.",
        }, status=404)

    item = get_object_or_404(
        CartItem,
        id=item_id,
        cart=cart,
    )

    item.delete()

    return JsonResponse({
        "success": True,
        **get_cart_totals(cart),
    })


@login_required(login_url="/account/")
def start_payment(request, order_number):

    order = get_object_or_404(
        Order,
        order_number=order_number,
        user=request.user,
    )

    if order.payment_status == Order.PaymentStatus.PAID:
        messages.info(request, "این سفارش قبلاً پرداخت شده است.")
        return redirect("shop:payment_result")

    if order.status == Order.Status.CANCELLED:
        messages.error(request, "این سفارش لغو شده است.")
        return redirect("shop:payment_result")

    merchant_id = settings.ZARINPAL_MERCHANT_ID

    if not merchant_id:
        messages.error(request, "تنظیمات درگاه پرداخت کامل نیست.")
        return redirect("shop:payment_result")

    sandbox = settings.ZARINPAL_SANDBOX

    if sandbox:
        api_url = "https://sandbox.zarinpal.com/pg/v4/payment/request.json"
        gateway_url = "https://sandbox.zarinpal.com/pg/StartPay/"
    else:
        api_url = "https://api.zarinpal.com/pg/v4/payment/request.json"
        gateway_url = "https://www.zarinpal.com/pg/StartPay/"

    payment = order.payments.filter(
        status=Payment.Status.PENDING,
    ).exclude(
        authority__isnull=True,
    ).exclude(
        authority="",
    ).first()

    if payment:
        return redirect(f"{gateway_url}{payment.authority}")

    payment = Payment.objects.create(
        order=order,
        amount=order.total_amount,
        gateway=Payment.Gateway.ZARINPAL,
        status=Payment.Status.PENDING,
    )

    callback_url = request.build_absolute_uri(
        reverse("shop:payment_result")
    )

    payload = {
        "merchant_id": merchant_id,
        "amount": int(order.total_amount) * 10,
        "description": f"پرداخت سفارش {order.order_number}",
        "callback_url": callback_url,
        "metadata": {
            "mobile": order.recipient_phone,
        },
    }

    try:
        response = requests.post(
            api_url,
            json=payload,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            timeout=20,
        )

        print("ZARINPAL HTTP STATUS:", response.status_code)
        print("ZARINPAL RESPONSE:", response.text)

        result = response.json()

        data = result.get("data") or {}

        if (
            response.ok
            and data.get("code") == 100
            and data.get("authority")
        ):
            payment.authority = data["authority"]
            payment.save(
                update_fields=["authority", "updated_at"]
            )

            redirect_url = f"{gateway_url}{payment.authority}"

            print("GATEWAY REDIRECT URL:", redirect_url)

            return redirect(redirect_url)

        payment.status = Payment.Status.FAILED
        payment.save(update_fields=["status", "updated_at"])

        order.payment_status = Order.PaymentStatus.FAILED
        order.save(update_fields=["payment_status", "updated_at"])

        print("ZARINPAL ERRORS:", result.get("errors"))

        messages.error(
            request,
            "ایجاد درخواست پرداخت ناموفق بود. لطفاً دوباره تلاش کنید."
        )

    except requests.RequestException as error:
        print("ZARINPAL CONNECTION ERROR:", str(error))

        payment.status = Payment.Status.FAILED
        payment.save(update_fields=["status", "updated_at"])

        order.payment_status = Order.PaymentStatus.FAILED
        order.save(update_fields=["payment_status", "updated_at"])

        messages.error(
            request,
            "ارتباط با درگاه پرداخت برقرار نشد."
        )

    except ValueError as error:
        print("ZARINPAL RESPONSE ERROR:", str(error))

        payment.status = Payment.Status.FAILED
        payment.save(update_fields=["status", "updated_at"])

        order.payment_status = Order.PaymentStatus.FAILED
        order.save(update_fields=["payment_status", "updated_at"])

        messages.error(
            request,
            "پاسخ دریافتی از درگاه معتبر نیست."
        )

    return redirect("shop:payment_result")