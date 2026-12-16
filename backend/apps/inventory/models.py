from django.conf import settings
from django.db import models
from django.db.models import Q


class InventoryRecord(models.Model):
    """Current single-store on-hand stock for a product."""

    product = models.OneToOneField(
        "catalog.Product",
        on_delete=models.CASCADE,
        related_name="inventory",
    )
    quantity_on_hand = models.IntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["product__sku"]
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity_on_hand__gte=0),
                name="inventory_quantity_on_hand_gte_0",
            ),
        ]

    def __str__(self):
        return f"{self.product.sku}: {self.quantity_on_hand}"


class StockMovement(models.Model):
    """Immutable audit log of all inventory quantity changes."""

    class Reason(models.TextChoices):
        RESTOCK = "restock", "Restock"
        ADJUSTMENT = "adjustment", "Manual Adjustment"
        ORDER_PLACED = "order_placed", "Order Placed"
        ORDER_CANCELLED = "order_cancelled", "Order Cancelled"

    inventory = models.ForeignKey(
        InventoryRecord,
        on_delete=models.CASCADE,
        related_name="movements",
    )
    quantity_delta = models.IntegerField()
    reason = models.CharField(max_length=32, choices=Reason.choices)
    reference = models.CharField(max_length=120, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_movements",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=~Q(quantity_delta=0),
                name="inventory_movement_delta_nonzero",
            ),
        ]

    def __str__(self):
        return f"{self.inventory.product.sku} ({self.quantity_delta:+d}) [{self.reason}]"
