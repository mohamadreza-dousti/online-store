import re
import secrets
from datetime import timedelta
from django.conf import settings
from django.contrib.auth.hashers import make_password, check_password
from django.db import transaction
from django.utils import timezone
from apps.account.models import User, OTPCode


class OTPError(Exception):
    pass


def generate_otp():
    return f"{secrets.randbelow(1000000):06d}"


@transaction.atomic
def create_otp(phone_number):
    if not re.fullmatch(r"09\d{9}", phone_number):
        raise OTPError("شماره موبایل معتبر نیست.")
    latest_otp = (
        OTPCode.objects
        .select_for_update()
        .filter(phone_number=phone_number)
        .order_by("-created_at")
        .first()
    )
    now = timezone.now()
    if latest_otp:
        elapsed = (now - latest_otp.created_at).total_seconds()
        if elapsed < settings.OTP_RESEND_INTERVAL_SECONDS:
            remaining = (
                settings.OTP_RESEND_INTERVAL_SECONDS - int(elapsed)
            )
            raise OTPError(
                f"لطفاً {remaining} ثانیه دیگر تلاش کنید."
            )

    code = generate_otp()
    user = User.objects.filter(
        phone_number=phone_number
    ).first()
    otp = OTPCode.objects.create(
        phone_number=phone_number,
        user=user,
        code_hash=make_password(code),
        expires_at=now + timedelta(
            seconds=settings.OTP_EXPIRY_SECONDS
        )
    )
    return otp, code

@transaction.atomic
def verify_otp(phone_number, code):
    otp = (
        OTPCode.objects
        .select_for_update()
        .filter(phone_number=phone_number)
        .order_by("-created_at")
        .first()
    )
    if not otp:
        return None, "کد تأیید یافت نشد."

    if not otp.is_usable:
        if otp.is_expired:
            return None, "کد تأیید منقضی شده است."

        if otp.is_blocked:
            return None, "تعداد تلاش‌های مجاز به پایان رسیده است."

        return None, "این کد قبلاً استفاده شده است."

    if not check_password(code, otp.code_hash):
        otp.attempts += 1
        otp.save(update_fields=["attempts"])

        return None, "کد تأیید اشتباه است."

    otp.is_used = True
    otp.save(update_fields=["is_used"])

    user, created = User.objects.get_or_create(
        phone_number=phone_number,
        defaults={"is_phone_verified": True}
    )

    if not user.is_phone_verified:
        user.is_phone_verified = True
        user.save(update_fields=["is_phone_verified"])

    return user, None