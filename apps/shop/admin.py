from django.contrib import admin
from django.utils.html import format_html

from .models import (
    Category,
    Color,
    Product,
    ProductImage,
    Review,
    Cart,
    CartItem,
    Order,
    OrderItem,
    Payment,
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "parent")
    list_display_links = ("name",)
    search_fields = ("name", "slug")
    list_filter = ("parent",)
    prepopulated_fields = {"slug": ("name",)}
    ordering = ("name",)


@admin.register(Color)
class ColorAdmin(admin.ModelAdmin):
    list_display = ("name", "color_preview", "hex_code")
    search_fields = ("name", "hex_code")
    ordering = ("name",)

    @admin.display(description="نمایش رنگ")
    def color_preview(self, obj):
        return format_html(
            '<span style="display:inline-block;width:25px;height:25px;'
            'border-radius:5px;background:{};border:1px solid #ccc;"></span>',
            obj.hex_code,
        )


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ("image", "image_preview", "alt_text", "sort_order")
    readonly_fields = ("image_preview",)
    ordering = ("sort_order",)

    @admin.display(description="پیش‌نمایش")
    def image_preview(self, obj):
        if obj and obj.image:
            try:
                return format_html(
                    '<img src="{}" style="width:80px;height:80px;'
                    'object-fit:cover;border-radius:8px;" />',
                    obj.image.url,
                )
            except ValueError:
                return "-"
        return "-"


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "category",
        "price",
        "sell_count",
        "created_at",
    )

    list_display_links = ("name",)

    list_filter = (
        "category",
        "colors",
        "created_at",
    )

    search_fields = (
        "name",
        "slug",
        "description",
        "material",
    )

    prepopulated_fields = {"slug": ("name",)}
    filter_horizontal = ("colors",)
    inlines = (ProductImageInline,)

    readonly_fields = (
        "sell_count",
        "created_at",
        "updated_at",
    )

    fieldsets = (
        ("اطلاعات اصلی", {
            "fields": (
                "name",
                "slug",
                "category",
                "description",
            )
        }),
        ("مشخصات محصول", {
            "fields": (
                "material",
                "size",
                "colors",
                "price",
                "sell_count",
            )
        }),
        ("تاریخ‌ها", {
            "fields": (
                "created_at",
                "updated_at",
            )
        }),
    )

    ordering = ("-created_at",)


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = (
        "product",
        "image_preview",
        "alt_text",
        "sort_order",
    )

    search_fields = (
        "product__name",
        "alt_text",
    )

    list_filter = ("product",)

    @admin.display(description="پیش‌نمایش")
    def image_preview(self, obj):
        if obj.image:
            try:
                return format_html(
                    '<img src="{}" style="width:70px;height:70px;'
                    'object-fit:cover;border-radius:8px;" />',
                    obj.image.url,
                )
            except ValueError:
                return "-"
        return "-"


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = (
        "product",
        "user",
        "rating",
        "status",
        "created_at",
    )

    list_filter = (
        "status",
        "rating",
        "created_at",
    )

    search_fields = (
        "product__name",
        "user__phone_number",
        "comment",
    )

    list_editable = ("status",)
    readonly_fields = ("created_at", "updated_at")
    ordering = ("-created_at",)


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    fields = ("product", "color", "quantity", "added_at", "updated_at")
    readonly_fields = ("added_at", "updated_at")


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "session_key",
        "status",
        "created_at",
    )

    list_filter = ("status", "created_at")

    search_fields = (
        "user__phone_number",
        "session_key",
    )

    inlines = (CartItemInline,)
    readonly_fields = ("created_at", "updated_at")
    ordering = ("-created_at",)

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "order",
        "amount",
        "gateway",
        "status",
        "tracking_code",
        "paid_at",
        "created_at",
    )

    list_filter = (
        "gateway",
        "status",
        "created_at",
    )

    search_fields = (
        "order__order_number",
        "authority",
        "transaction_id",
        "tracking_code",
    )

    readonly_fields = (
        "order",
        "amount",
        "status",
        "gateway",
        "authority",
        "transaction_id",
        "tracking_code",
        "paid_at",
        "created_at",
        "updated_at",
    )

    ordering = ("-created_at",)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = (
        "product",
        "product_name",
        "color_name",
        "unit_price",
        "quantity",
        "total_price",
    )
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):

    list_display = (
        "order_number",
        "user",
        "total_amount",
        "payment_status",
        "status",
        "created_at",
    )

    list_filter = (
        "payment_status",
        "status",
        "created_at",
    )

    search_fields = (
        "order_number",
        "user__phone_number",
        "recipient_name",
        "recipient_phone",
    )

    readonly_fields = (
        "order_number",
        "user",
        "address",
        "recipient_name",
        "recipient_phone",
        "province",
        "city",
        "postal_code",
        "full_address",
        "subtotal",
        "shipping_cost",
        "discount_amount",
        "total_amount",
        "created_at",
        "updated_at",
    )

    inlines = [OrderItemInline]

    ordering = ("-created_at",)
