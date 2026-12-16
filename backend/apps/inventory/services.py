from django.db import transaction

from apps.inventory.models import InventoryRecord, StockMovement


class InvalidStockAdjustmentError(Exception):
    """Raised when a stock delta is zero or would produce negative inventory."""


class InsufficientStockError(Exception):
    """Raised when requested stock exceeds available quantity_on_hand."""

    def __init__(self, product, available: int, requested: int):
        self.product = product
        self.available = available
        self.requested = requested
        super().__init__(
            f"Insufficient stock for SKU {product.sku}: requested {requested}, available {available}."
        )


@transaction.atomic
def adjust_stock(*, product, quantity_delta: int, reason: str, actor=None, reference: str = "") -> InventoryRecord:
    """Atomically lock InventoryRecord, validate non-negative balance, and log StockMovement."""
    if quantity_delta == 0:
        raise InvalidStockAdjustmentError("Stock adjustment delta must be non-zero.")

    InventoryRecord.objects.get_or_create(product=product, defaults={"quantity_on_hand": 0})
    record = InventoryRecord.objects.select_for_update().get(product=product)

    new_quantity = record.quantity_on_hand + quantity_delta
    if new_quantity < 0:
        raise InvalidStockAdjustmentError(
            f"Insufficient stock for SKU {product.sku}: on hand {record.quantity_on_hand}, delta {quantity_delta}."
        )

    record.quantity_on_hand = new_quantity
    record.save(update_fields=["quantity_on_hand", "updated_at"])

    StockMovement.objects.create(
        inventory=record,
        quantity_delta=quantity_delta,
        reason=reason,
        reference=reference,
        created_by=actor,
    )
    # Keep any in-memory Product instance cache consistent with the updated record.
    InventoryRecord.product.field.remote_field.set_cached_value(product, record)
    return record
