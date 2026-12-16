from rest_framework import serializers

from apps.inventory.models import InventoryRecord, StockMovement


class InventoryRecordSerializer(serializers.ModelSerializer):
    """Inventory stock summary per product."""

    product_id = serializers.IntegerField(source="product.id", read_only=True)
    sku = serializers.CharField(source="product.sku", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    is_active = serializers.BooleanField(source="product.is_active", read_only=True)

    class Meta:
        model = InventoryRecord
        fields = ("id", "product_id", "sku", "product_name", "is_active", "quantity_on_hand", "updated_at")
        read_only_fields = fields


class StockAdjustmentInputSerializer(serializers.Serializer):
    """Validate staff stock adjustment requests."""

    quantity_delta = serializers.IntegerField()
    reason = serializers.ChoiceField(
        choices=[
            StockMovement.Reason.RESTOCK,
            StockMovement.Reason.ADJUSTMENT,
        ],
        default=StockMovement.Reason.ADJUSTMENT,
    )
    reference = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")

    def validate_quantity_delta(self, value):
        if value == 0:
            raise serializers.ValidationError("quantity_delta must be non-zero.")
        return value


class StockMovementSerializer(serializers.ModelSerializer):
    """Read-only stock movement audit entry."""

    created_by_email = serializers.EmailField(source="created_by.email", read_only=True, default=None)

    class Meta:
        model = StockMovement
        fields = ("id", "quantity_delta", "reason", "reference", "created_by_email", "created_at")
        read_only_fields = fields
