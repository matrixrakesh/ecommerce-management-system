from rest_framework import serializers

from apps.cart.models import Cart, CartItem
from apps.cart.services import compute_cart_totals


class CartItemSerializer(serializers.ModelSerializer):
    """Read serializer for cart line items with server-calculated line totals."""

    product_id = serializers.IntegerField(source="product.id", read_only=True)
    sku = serializers.CharField(source="product.sku", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    unit_price = serializers.DecimalField(
        source="product.price", max_digits=10, decimal_places=2, read_only=True
    )
    line_total = serializers.SerializerMethodField()
    available_stock = serializers.SerializerMethodField()
    is_available = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = (
            "id",
            "product_id",
            "sku",
            "product_name",
            "unit_price",
            "quantity",
            "line_total",
            "available_stock",
            "is_available",
        )
        read_only_fields = fields

    def get_line_total(self, obj) -> str:
        return f"{(obj.product.price * obj.quantity):.2f}"

    def get_available_stock(self, obj) -> int:
        inv = getattr(obj.product, "inventory", None)
        return inv.quantity_on_hand if inv is not None else 0

    def get_is_available(self, obj) -> bool:
        return bool(obj.product.is_active and obj.product.category.is_active)


class AddCartItemSerializer(serializers.Serializer):
    """Validate payload for adding an item to the cart."""

    product_id = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1, default=1)


class UpdateCartItemSerializer(serializers.Serializer):
    """Validate payload for updating cart item quantity."""

    quantity = serializers.IntegerField(min_value=1)


class CartSerializer(serializers.ModelSerializer):
    """Read serializer for the customer's cart with server-computed totals."""

    items = CartItemSerializer(many=True, read_only=True)
    item_count = serializers.SerializerMethodField()
    subtotal = serializers.SerializerMethodField()
    total_amount = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ("id", "items", "item_count", "subtotal", "total_amount", "updated_at")
        read_only_fields = fields

    def _get_totals(self, obj):
        if not hasattr(self, "_cached_totals"):
            self._cached_totals = {}
        if obj.id not in self._cached_totals:
            self._cached_totals[obj.id] = compute_cart_totals(obj)
        return self._cached_totals[obj.id]

    def get_item_count(self, obj) -> int:
        return self._get_totals(obj)[0]

    def get_subtotal(self, obj) -> str:
        return f"{self._get_totals(obj)[1]:.2f}"

    def get_total_amount(self, obj) -> str:
        return f"{self._get_totals(obj)[1]:.2f}"
