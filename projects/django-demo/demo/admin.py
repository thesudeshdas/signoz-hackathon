from django.contrib import admin

from .models import Category, Order, OrderItem, Product, ScenarioState


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "stock", "is_active")
    list_filter = ("category", "is_active")
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = (
        "product",
        "product_name",
        "unit_price",
        "quantity",
        "line_total",
    )


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("number", "email", "status", "total_amount", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("email", "delivery_name", "idempotency_key")
    inlines = (OrderItemInline,)


@admin.register(ScenarioState)
class ScenarioStateAdmin(admin.ModelAdmin):
    list_display = ("scenario_id", "title", "is_armed", "trigger_count", "updated_at")
    list_filter = ("is_armed",)


# Register your models here.
