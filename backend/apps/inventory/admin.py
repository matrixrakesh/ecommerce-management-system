from django.contrib import admin

from apps.inventory.models import InventoryRecord, StockMovement


@admin.register(InventoryRecord)
class InventoryRecordAdmin(admin.ModelAdmin):
    list_display = ("product", "quantity_on_hand", "updated_at")
    search_fields = ("product__sku", "product__name")


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ("inventory", "quantity_delta", "reason", "reference", "created_by", "created_at")
    list_filter = ("reason",)
    search_fields = ("inventory__product__sku", "reference")
    readonly_fields = ("inventory", "quantity_delta", "reason", "reference", "created_by", "created_at")
