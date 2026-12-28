import json
import re
from django.conf import settings
from django.contrib.auth import login, logout
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_protect
from .services.otp import create_otp, verify_otp, OTPError
from django.contrib.auth.decorators import login_required
from apps.shop.models import Order
from django.shortcuts import redirect
from django.db import transaction
from apps.shop.models import Cart, CartItem
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from .models import Address
from django.contrib import messages
from django.shortcuts import  get_object_or_404



@login_required(login_url="/account/")
def address(request):
    next_url = request.GET.get("next") or request.POST.get("next")

    addresses = Address.objects.filter(
        user=request.user
    ).order_by("-is_default", "-created_at")

    if request.method == "POST":
        action = request.POST.get("action")
        address_obj = None

        if action in ["edit_address", "delete_address"]:
            address_obj = addresses.filter(
                id=request.POST.get("address_id")
            ).first()

            if not address_obj:
                return redirect("account:address")

        if action == "add_address":
            first_name = request.POST.get("first_name", "").strip()
            last_name = request.POST.get("last_name", "").strip()
            phone = request.POST.get("phone", "").strip()
            title = request.POST.get("title", "").strip()
            province = request.POST.get("province", "").strip()
            city = request.POST.get("city", "").strip()
            postal_code = request.POST.get("postal_code", "").strip()
            full_address = request.POST.get("full_address", "").strip()
            plaque = request.POST.get("plaque", "").strip()
            unit = request.POST.get("unit", "").strip()

            address_parts = [full_address]

            if plaque:
                address_parts.append(f"پلاک {plaque}")

            if unit:
                address_parts.append(f"واحد {unit}")

            address_obj = Address(
                user=request.user,
                title=title,
                recipient_name=f"{first_name} {last_name}".strip(),
                recipient_phone=phone,
                province=province,
                city=city,
                postal_code=postal_code,
                full_address="، ".join(address_parts),
                is_default=not addresses.exists(),
            )

        elif action == "edit_address":
            address_obj.title = request.POST.get("title", "").strip()
            address_obj.recipient_name = request.POST.get("recipient_name", "").strip()
            address_obj.recipient_phone = request.POST.get("recipient_phone", "").strip()
            address_obj.province = request.POST.get("province", "").strip()
            address_obj.city = request.POST.get("city", "").strip()
            address_obj.postal_code = request.POST.get("postal_code", "").strip()
            address_obj.full_address = request.POST.get("full_address", "").strip()

        elif action == "delete_address":
            was_default = address_obj.is_default
            deleted_id = address_obj.id

            address_obj.delete()

            if request.session.get("selected_address") == deleted_id:
                request.session.pop("selected_address", None)

            if was_default:
                new_default = Address.objects.filter(
                    user=request.user
                ).order_by("-created_at").first()

                if new_default:
                    new_default.is_default = True
                    new_default.save(update_fields=["is_default"])

            return redirect("account:address")

        else:
            return redirect("account:address")

        try:
            address_obj.full_clean()
            address_obj.save()

            if action == "add_address":
                request.session["selected_address"] = address_obj.id
                request.session.modified = True

            return redirect(next_url if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ) else "account:address")

        except ValidationError as error:
            form_errors = []

            for field_errors in error.message_dict.values():
                form_errors.extend(field_errors)

            return render(request, "account/address.html", {
                "addresses": addresses,
                "form_data": request.POST if action == "add_address" else {},
                "form_errors": form_errors,
            })

    return render(request, "account/address.html", {
        "addresses": addresses,
        "form_data": {},
        "form_errors": [],
    })



def account(request):
    if request.user.is_authenticated:
        return redirect("/")

    return render(request, "account/login.html")


def send_otp_response(phone_number):
    try:
        otp, code = create_otp(phone_number)
        if settings.DEBUG:
            print(f"\n[DEVELOPMENT OTP] {phone_number}: {code}\n")

        return JsonResponse({
            "success": True,
            "message": "کد تأیید با موفقیت ارسال شد.",
            "expires_in": settings.OTP_EXPIRY_SECONDS,
            "resend_after": settings.OTP_RESEND_INTERVAL_SECONDS,
        })

    except OTPError as error:
        return JsonResponse({
            "success": False,
            "message": str(error),
        }, status=400)


@require_POST
@csrf_protect
def send_otp(request):
    phone_number = request.POST.get("phone", "").strip()

    if not re.fullmatch(r"09\d{9}", phone_number):
        return JsonResponse({
            "success": False,
            "message": "شماره موبایل معتبر نیست.",
        }, status=400)

    if not settings.DEBUG:
        return JsonResponse({
            "success": False,
            "message": "سرویس ارسال پیامک هنوز فعال نشده است.",
        }, status=503)

    return send_otp_response(phone_number)


@require_POST
@csrf_protect
def verify_otp_view(request):
    phone_number = request.POST.get("phone", "").strip()
    code = request.POST.get("code", "").strip()

    if not re.fullmatch(r"09\d{9}", phone_number):
        return JsonResponse({
            "success": False,
            "message": "شماره موبایل معتبر نیست.",
        }, status=400)

    if not re.fullmatch(r"\d{6}", code):
        return JsonResponse({
            "success": False,
            "message": "کد تأیید باید ۶ رقم باشد.",
        }, status=400)

    user, error = verify_otp(phone_number, code)

    if error:
        return JsonResponse({
            "success": False,
            "message": error,
        }, status=400)

    if not user.is_active:
        return JsonResponse({
            "success": False,
            "message": "حساب کاربری شما غیرفعال است.",
        }, status=403)
    guest_session_key = request.session.session_key

    guest_cart = None

    if guest_session_key:
        guest_cart = Cart.objects.filter(
            session_key=guest_session_key,
            user__isnull=True,
            status=Cart.Status.ACTIVE,
        ).first()

    login(
        request,
        user,
        backend="django.contrib.auth.backends.ModelBackend"
    )

    with transaction.atomic():

        user_cart = Cart.objects.filter(
            user=user,
            status=Cart.Status.ACTIVE,
        ).first()

        if guest_cart:

            if user_cart:

                guest_items = guest_cart.items.select_related(
                    "product",
                    "color",
                )

                for guest_item in guest_items:

                    user_item, created = CartItem.objects.get_or_create(
                        cart=user_cart,
                        product=guest_item.product,
                        color=guest_item.color,
                        defaults={
                            "quantity": guest_item.quantity,
                        },
                    )

                    if not created:
                        user_item.quantity += guest_item.quantity
                        user_item.save(
                            update_fields=["quantity", "updated_at"]
                        )
                guest_cart.delete()

            else:
                guest_cart.user = user
                guest_cart.session_key = None
                guest_cart.save(
                    update_fields=["user", "session_key", "updated_at"]
                )

    next_url = request.POST.get("next", "/")

    if not url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        next_url = "/"

    return JsonResponse({
        "success": True,
        "message": "ورود با موفقیت انجام شد.",
        "redirect_url": next_url,
    })


@login_required
def dashboard(request):
    user = request.user

    orders = (
        user.orders
        .all()
        .prefetch_related("items")
        .order_by("-created_at")
    )

    context = {
        "user": user,
        "orders_count": orders.count(),
        "addresses_count": user.addresses.count(),
        "recent_orders": orders[:3],
    }

    return render(request, "account/dashboard.html", context)

@login_required
def orders(request):
    user_orders = (
        request.user.orders
        .prefetch_related("items", "payments")
        .order_by("-created_at")
    )

    context = {
        "orders": user_orders,
        "orders_count": user_orders.count(),
    }

    return render(request, "account/orders.html", context)



@login_required
def order_detail(request, order_number):
    order = get_object_or_404(
        Order.objects
        .filter(user=request.user)
        .prefetch_related("items", "payments"),
        order_number=order_number
    )

    context = {
        "order": order,
        "items": order.items.all(),
        "payments": order.payments.all(),
    }

    return render(
        request,
        "account/order_detail.html",
        context
    )


def logout_view(request):
    logout(request)
    return redirect("/")

@login_required(login_url="/account/")
def profile_edit(request):

    user = request.user

    if request.method == "POST":

        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()

        if not first_name or not last_name:
            messages.error(request, "لطفاً نام و نام خانوادگی را وارد کنید.")

        elif len(first_name) > 100 or len(last_name) > 100:
            messages.error(request, "نام یا نام خانوادگی بیش از حد طولانی است.")

        else:
            user.first_name = first_name
            user.last_name = last_name
            user.save(update_fields=["first_name", "last_name"])

            messages.success(request, "اطلاعات حساب کاربری با موفقیت به‌روزرسانی شد.")

            return redirect("account:profile_edit")

    context = {
        "user": user,
    }

    return render(request, "account/profile_edit.html", context)

@login_required(login_url="/account/")
@require_POST
def order_delete(request, order_number):
    order = get_object_or_404(
        request.user.orders.all(),
        order_number=order_number
    )

    if order.status != "pending_payment":
        messages.error(
            request,
            "امکان حذف این سفارش وجود ندارد."
        )
        return redirect(
            "account:order_detail",
            order_number=order.order_number
        )

    if order.payments.filter(status="successful").exists():
        messages.error(
            request,
            "سفارش پرداخت‌شده قابل حذف نیست."
        )
        return redirect(
            "account:order_detail",
            order_number=order.order_number
        )

    order.payments.all().delete()
    order.delete()

    messages.success(
        request,
        "سفارش با موفقیت حذف شد."
    )

    return redirect("account:orders")