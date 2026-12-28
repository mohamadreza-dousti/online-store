import uuid

from django.conf import settings
from django.core.validators import (
    MaxValueValidator,
    MinValueValidator,
    RegexValidator,
)
from django.db import models
from django.db.models import Q, F

from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps
from django.core.files.base import ContentFile

class Category(models.Model):
    parent = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="children",
    )
    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=180, unique=True)
    image = models.ImageField(
        upload_to="categories/",
        blank=True
    )
    class Meta:
        ordering = ["name"]
        verbose_name = "دسته‌بندی"
        verbose_name_plural = "دسته‌بندی‌ها"

    def __str__(self):
        return self.name

class Color(models.Model):
    name = models.CharField(max_length=100)

    hex_code = models.CharField(
        max_length=7,
        validators=[
            RegexValidator(
                regex=r"^#[0-9A-Fa-f]{6}$",
                message="کد رنگ باید به شکل #RRGGBB باشد.",
            )
        ],
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "رنگ"
        verbose_name_plural = "رنگ‌ها"

    def __str__(self):
        return self.name

class Product(models.Model):
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
    )

    colors = models.ManyToManyField(
        Color,
        blank=True,
        related_name="products",
    )

    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)

    description = models.TextField()

    material = models.CharField(
        max_length=150,
        blank=True,
    )

    size = models.CharField(
        max_length=100,
        blank=True,
    )

    price = models.DecimalField(
        max_digits=14,
        decimal_places=0,
        validators=[MinValueValidator(0)],
    )

    sell_count = models.PositiveIntegerField(
        default=0,
        editable=False
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "محصول"
        verbose_name_plural = "محصولات"

    def __str__(self):
        return self.name

    @property
    def ordered_images(self):
        return self.images.all()

class ProductImage(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images",
    )

    image = models.ImageField(upload_to="products/")

    alt_text = models.CharField(
        max_length=250,
        blank=True,
    )

    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["product", "sort_order"],
                name="shop_img_product_order_uniq",
            ),
        ]
        verbose_name = "تصویر محصول"
        verbose_name_plural = "تصاویر محصولات"

    def __str__(self):
        return f"تصویر {self.product.name}"
    
    def save(self, *args, **kwargs):
        if self.image and not self.image._committed:
            img = Image.open(self.image)
            img = ImageOps.exif_transpose(img)
            if img.mode not in ('RGB', 'RGBA'):
                img = img.convert('RGBA' if 'A' in img.getbands() else 'RGB')
            max_size = (1200, 1200)
            img.thumbnail(max_size, Image.Resampling.LANCZOS)
            output = BytesIO()
            img.save(
                output,
                format='WEBP',
                quality=82,
                method=6
            )
            output.seek(0)
            filename = Path(self.image.name).stem + '.webp'
            self.image.save(
                filename,
                ContentFile(output.read()),
                save=False
            )
        super().save(*args, **kwargs)

class Review(models.Model):

    class Status(models.TextChoices):
        PUBLISHED = "published", "منتشر شده"
        HIDDEN = "hidden", "مخفی"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reviews",
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="reviews",
    )

    rating = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(1),
            MaxValueValidator(5),
        ],
    )

    comment = models.TextField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PUBLISHED,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "product"],
                name="shop_review_user_product_uniq",
            ),
            models.CheckConstraint(
                condition=Q(rating__gte=1) & Q(rating__lte=5),
                name="shop_review_rating_1_5",
            ),
        ]
        indexes = [
            models.Index(
                fields=["product", "status"],
                name="shop_review_prod_status_idx",
            ),
        ]
        verbose_name = "نظر مشتری"
        verbose_name_plural = "نظرات مشتریان"

    def __str__(self):
        return f"{self.user} - {self.product}"

class Cart(models.Model):

    class Status(models.TextChoices):
        ACTIVE = "active", "فعال"
        CONVERTED = "converted", "تبدیل شده به سفارش"
        ABANDONED = "abandoned", "رها شده"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="carts",
    )

    session_key = models.CharField(
        max_length=40,
        null=True,
        blank=True,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(user__isnull=False, session_key__isnull=True)
                    | Q(user__isnull=True, session_key__isnull=False)
                ),
                name="shop_cart_owner_or_session",
            ),
            models.UniqueConstraint(
                fields=["user"],
                condition=Q(
                    status="active",
                    user__isnull=False,
                ),
                name="shop_cart_user_active_uniq",
            ),
            models.UniqueConstraint(
                fields=["session_key"],
                condition=Q(
                    status="active",
                    user__isnull=True,
                ),
                name="shop_cart_session_active_uniq",
            ),
        ]
        verbose_name = "سبد خرید"
        verbose_name_plural = "سبدهای خرید"

    def __str__(self):
        if self.user:
            return f"سبد خرید {self.user}"
        return f"سبد خرید مهمان {self.session_key}"

class CartItem(models.Model):

    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name="items",
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="cart_items",
    )

    color = models.ForeignKey(
        Color,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cart_items",
    )

    quantity = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
    )

    added_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["added_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["cart", "product", "color"],
                name="shop_cartitem_color_uniq",
            ),
            models.UniqueConstraint(
                fields=["cart", "product"],
                condition=Q(color__isnull=True),
                name="shop_cartitem_no_color_uniq",
            ),
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name="shop_cartitem_quantity_gt0",
            ),
        ]
        verbose_name = "آیتم سبد خرید"
        verbose_name_plural = "آیتم‌های سبد خرید"

    def __str__(self):
        return f"{self.product.name} × {self.quantity}"

class Order(models.Model):

    class PaymentStatus(models.TextChoices):
        UNPAID = "unpaid", "پرداخت نشده"
        PAID = "paid", "پرداخت شده"
        FAILED = "failed", "پرداخت ناموفق"
        REFUNDED = "refunded", "مسترد شده"

    class Status(models.TextChoices):
        PENDING_PAYMENT = "pending_payment", "در انتظار پرداخت"
        IN_PROGRESS = "in_progress", "در حال پردازش"
        SHIPPED = "shipped", "ارسال شده"
        DELIVERED = "delivered", "تحویل داده شده"
        CANCELLED = "cancelled", "لغو شده"

    cart = models.OneToOneField(
        Cart,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="order",
        verbose_name="سبد خرید",
    )

    payment_status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.UNPAID,
        verbose_name="وضعیت پرداخت",
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="orders",
    )

    order_number = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
    )

    address = models.ForeignKey(
        "account.Address",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )

    recipient_name = models.CharField(max_length=200)
    recipient_phone = models.CharField(max_length=11)

    province = models.CharField(max_length=100)
    city = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=10)
    full_address = models.TextField()

    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.PENDING_PAYMENT,
    )

    subtotal = models.DecimalField(
        max_digits=14,
        decimal_places=0,
        validators=[MinValueValidator(0)],
    )

    shipping_cost = models.DecimalField(
        max_digits=14,
        decimal_places=0,
        default=0,
        validators=[MinValueValidator(0)],
    )

    discount_amount = models.DecimalField(
        max_digits=14,
        decimal_places=0,
        default=0,
        validators=[MinValueValidator(0)],
    )

    total_amount = models.DecimalField(
        max_digits=14,
        decimal_places=0,
        validators=[MinValueValidator(0)],
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def customer_status(self):
        if self.status == self.Status.CANCELLED:
            return "لغو شده"

        if self.status == self.Status.DELIVERED:
            return "تحویل داده شده"

        if self.status == self.Status.SHIPPED:
            return "ارسال شده"

        if self.payment_status == self.PaymentStatus.PAID:
            return "پرداخت شده"

        return "در انتظار پرداخت"


    @property
    def customer_status_class(self):
        if self.status == self.Status.CANCELLED:
            return "cancelled"

        if self.status == self.Status.DELIVERED:
            return "delivered"

        if self.status == self.Status.SHIPPED:
            return "shipped"

        if self.payment_status == self.PaymentStatus.PAID:
            return "paid"

        return "pending"

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["user", "-created_at"],
                name="shop_order_user_date_idx",
            ),
            models.Index(
                fields=["status", "-created_at"],
                name="shop_order_status_date_idx",
            ),
        ]
        verbose_name = "سفارش"
        verbose_name_plural = "سفارش‌ها"

    def __str__(self):
        return str(self.order_number)

class OrderItem(models.Model):

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
    )

    color = models.ForeignKey(
        Color,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
    )

    product_name = models.CharField(max_length=200)

    color_name = models.CharField(
        max_length=100,
        blank=True,
    )

    unit_price = models.DecimalField(
        max_digits=14,
        decimal_places=0,
        validators=[MinValueValidator(0)],
    )

    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
    )

    total_price = models.DecimalField(
        max_digits=14,
        decimal_places=0,
        validators=[MinValueValidator(0)],
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["order", "product", "color"],
                name="shop_orderitem_color_uniq",
            ),
            models.UniqueConstraint(
                fields=["order", "product"],
                condition=Q(
                    color__isnull=True,
                    product__isnull=False,
                ),
                name="shop_orderitem_no_color_uniq",
            ),
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name="shop_orderitem_quantity_gt0",
            ),
        ]
        verbose_name = "آیتم سفارش"
        verbose_name_plural = "آیتم‌های سفارش"

    def __str__(self):
        return f"{self.product_name} × {self.quantity}"

class Payment(models.Model):

    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار پرداخت"
        SUCCESSFUL = "successful", "پرداخت موفق"
        FAILED = "failed", "پرداخت ناموفق"

    class Gateway(models.TextChoices):
        ZARINPAL = "zarinpal", "زرین‌پال"

    order = models.ForeignKey(
        Order,
        on_delete=models.PROTECT,
        related_name="payments",
    )

    amount = models.DecimalField(
        max_digits=14,
        decimal_places=0,
        validators=[MinValueValidator(1)],
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )

    gateway = models.CharField(
        max_length=30,
        choices=Gateway.choices,
        default=Gateway.ZARINPAL,
    )

    authority = models.CharField(
        max_length=64,
        unique=True,
        null=True,
        blank=True,
    )

    transaction_id = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True,
    )

    tracking_code = models.CharField(
        max_length=100,
        blank=True,
    )

    paid_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    ~Q(status="successful")
                    | Q(paid_at__isnull=False)
                ),
                name="shop_payment_success_paid_at",
            ),
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="shop_payment_amount_gt0",
            ),
        ]
        indexes = [
            models.Index(
                fields=["order", "status"],
                name="shop_payment_order_status_idx",
            ),
        ]
        verbose_name = "پرداخت"
        verbose_name_plural = "پرداخت‌ها"

    def __str__(self):
        return f"پرداخت سفارش {self.order.order_number}"
