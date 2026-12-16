from django.contrib import admin

from apps.catalog.models import Category, Product, ProductImage


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "parent", "slug", "display_order", "show_in_menu", "is_active")
    list_filter = ("is_active", "show_in_menu", "parent")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("sku", "brand", "name", "category", "price", "is_active", "updated_at")
    list_filter = ("is_active", "category", "brand")
    search_fields = ("sku", "brand", "name", "description")
    inlines = [ProductImageInline]
