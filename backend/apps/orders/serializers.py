from rest_framework import serializers

from apps.orders.models import Order, OrderItem, OrderStatusHistory


class OrderItemSerializer(serializers.ModelSerializer):
    """Immutable order item snapshot serializer."""

    class Meta:
        model = OrderItem
        fields = (
            "id",
            "product_id",
            "sku_snapshot",
            "name_snapshot",
            "unit_price",
            "quantity",
            "line_total",
        )
        read_only_fields = fields


class OrderStatusHistorySerializer(serializers.ModelSerializer):
    """Audit trail entry for order status changes."""

    changed_by_email = serializers.EmailField(source="changed_by.email", read_only=True, default=None)

    class Meta:
        model = OrderStatusHistory
        fields = ("id", "old_status", "new_status", "changed_by_email", "note", "changed_at")
        read_only_fields = fields


class OrderSerializer(serializers.ModelSerializer):
    """Order list/detail serializer."""

    customer_email = serializers.EmailField(source="user.email", read_only=True)
    payment_method_display = serializers.CharField(
        source="get_payment_method_display", read_only=True
    )
    items = OrderItemSerializer(many=True, read_only=True)
    status_history = OrderStatusHistorySerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = (
            "id",
            "order_number",
            "customer_email",
            "status",
            "payment_method",
            "payment_method_display",
            "payment_status",
            "paypal_order_id",
            "paypal_capture_id",
            "subtotal",
            "total_amount",
            "shipping_address_snapshot",
            "items",
            "status_history",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class CheckoutInputSerializer(serializers.Serializer):
    """Validate customer checkout request."""

    address_id = serializers.IntegerField(min_value=1)
    payment_method = serializers.ChoiceField(
        choices=Order.PaymentMethod.choices,
        default=Order.PaymentMethod.COD,
    )
    idempotency_key = serializers.CharField(max_length=64, required=False, allow_blank=False)


class PayPalCreateSerializer(serializers.Serializer):
    """Validate request to initiate a PayPal Standard or Express Checkout order."""

    address_id = serializers.IntegerField(min_value=1)
    payment_method = serializers.ChoiceField(
        choices=[
            Order.PaymentMethod.PAYPAL_STANDARD,
            Order.PaymentMethod.PAYPAL_EXPRESS,
        ]
    )
    idempotency_key = serializers.CharField(max_length=64, required=False, allow_blank=False)


class PayPalCaptureSerializer(serializers.Serializer):
    """Validate request to capture an approved PayPal order."""

    order_id = serializers.IntegerField(min_value=1)
    paypal_order_id = serializers.CharField(max_length=64)


class PayPalCancelSerializer(serializers.Serializer):
    """Validate request to cancel an unpaid PayPal order."""

    order_id = serializers.IntegerField(min_value=1)


class OrderStatusUpdateSerializer(serializers.Serializer):
    """Validate staff order status transition requests."""

    status = serializers.ChoiceField(choices=Order.Status.choices)
    note = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
