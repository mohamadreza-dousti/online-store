from django.conf import settings
from django.db import models
from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin
)
from django.core.validators import RegexValidator
from django.utils import timezone


iran_phone_validator = RegexValidator(
    regex=r'^09\d{9}$',
    message="شماره موبایل باید با فرمت 09xxxxxxxxx وارد شود."
)


class UserManager(BaseUserManager):

    def create_user(self, phone_number, password=None, **extra_fields):
        if not phone_number:
            raise ValueError("شماره موبایل الزامی است.")

        phone_number = phone_number.strip()

        user = self.model(
            phone_number=phone_number,
            **extra_fields
        )

        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()

        user.save(using=self._db)
        return user

    def create_superuser(self, phone_number, password=None, **extra_fields):
        if not password:
            raise ValueError("مدیر باید رمز عبور داشته باشد.")

        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("is_phone_verified", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")

        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(
            phone_number,
            password,
            **extra_fields
        )


class User(AbstractBaseUser, PermissionsMixin):

    phone_number = models.CharField(
        max_length=11,
        unique=True,
        validators=[iran_phone_validator],
        verbose_name="شماره موبایل"
    )

    first_name = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="نام"
    )

    last_name = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="نام خانوادگی"
    )

    is_phone_verified = models.BooleanField(
        default=False,
        verbose_name="تأیید شماره موبایل"
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="فعال"
    )

    is_staff = models.BooleanField(
        default=False,
        verbose_name="دسترسی به پنل مدیریت"
    )

    date_joined = models.DateTimeField(
        default=timezone.now,
        verbose_name="تاریخ عضویت"
    )

    objects = UserManager()

    USERNAME_FIELD = "phone_number"
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = "کاربر"
        verbose_name_plural = "کاربران"

    def __str__(self):
        return self.phone_number


class Address(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="addresses",
        verbose_name="کاربر"
    )

    title = models.CharField(
        max_length=100,
        verbose_name="عنوان آدرس"
    )

    recipient_name = models.CharField(
        max_length=150,
        verbose_name="نام گیرنده"
    )

    recipient_phone = models.CharField(
        max_length=11,
        validators=[iran_phone_validator],
        verbose_name="شماره موبایل گیرنده"
    )

    province = models.CharField(
        max_length=100,
        verbose_name="استان"
    )

    city = models.CharField(
        max_length=100,
        verbose_name="شهر"
    )

    postal_code = models.CharField(
        max_length=10,
        verbose_name="کد پستی"
    )

    full_address = models.TextField(
        verbose_name="آدرس کامل"
    )

    is_default = models.BooleanField(
        default=False,
        verbose_name="آدرس پیش‌فرض"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user"],
                condition=models.Q(is_default=True),
                name="account_one_default_address_per_user",
            ),
        ]
        verbose_name = "آدرس"
        verbose_name_plural = "آدرس‌ها"

    def __str__(self):
        return f"{self.title} - {self.user.phone_number}"


class OTPCode(models.Model):

    phone_number = models.CharField(
        max_length=11,
        validators=[iran_phone_validator],
        db_index=True,
        verbose_name="شماره موبایل"
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="otp_codes",
        null=True,
        blank=True,
        verbose_name="کاربر"
    )

    code_hash = models.CharField(
        max_length=128,
        verbose_name="هش کد"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="زمان ایجاد"
    )

    expires_at = models.DateTimeField(
        verbose_name="زمان انقضا"
    )

    attempts = models.PositiveSmallIntegerField(
        default=0,
        verbose_name="تعداد تلاش ناموفق"
    )

    is_used = models.BooleanField(
        default=False,
        verbose_name="استفاده شده"
    )

    class Meta:
        verbose_name = "کد تأیید"
        verbose_name_plural = "کدهای تأیید"
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["phone_number", "is_used"],
                name="otp_phone_used_idx"
            ),
        ]

    def __str__(self):
        return f"OTP - {self.phone_number}"

    @property
    def is_expired(self):
        return timezone.now() >= self.expires_at

    @property
    def is_blocked(self):
        return self.attempts >= settings.OTP_MAX_ATTEMPTS

    @property
    def is_usable(self):
        return (
            not self.is_used
            and not self.is_expired
            and not self.is_blocked
        )