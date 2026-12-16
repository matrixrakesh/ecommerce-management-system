from decimal import Decimal

from django.utils.text import slugify
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.catalog.models import Category, Product, ProductImage


class CategorySerializer(serializers.ModelSerializer):
    """Public and admin serializer for categories."""

    slug = serializers.SlugField(required=False, allow_blank=True)
    parent_name = serializers.CharField(source="parent.name", read_only=True, default=None)

    class Meta:
        model = Category
        fields = (
            "id",
            "parent",
            "parent_name",
            "name",
            "slug",
            "description",
            "display_order",
            "show_in_menu",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "parent_name", "created_at", "updated_at")

    def validate(self, attrs):
        parent = attrs.get("parent", getattr(self.instance, "parent", None))
        if self.instance and parent:
            if parent.id == self.instance.id:
                raise serializers.ValidationError({"parent": "A category cannot be its own parent."})
            visited = {self.instance.id}
            cursor = parent
            while cursor is not None:
                if cursor.id in visited:
                    raise serializers.ValidationError(
                        {"parent": "Circular category hierarchy is not allowed."}
                    )
                visited.add(cursor.id)
                cursor = cursor.parent
        if not attrs.get("slug") and attrs.get("name") and not self.instance:
            base = f"{parent.slug}-{attrs['name']}" if parent else attrs["name"]
            attrs["slug"] = slugify(base)
        return attrs


class MenuCategorySerializer(serializers.ModelSerializer):
    """Recursive category tree serializer for top navigation mega-menus."""

    children = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ("id", "name", "slug", "display_order", "children")

    @extend_schema_field(serializers.ListField(child=serializers.DictField()))
    def get_children(self, obj):
        visited = set(self.context.get("visited_ids", set()))
        visited.add(obj.id)
        active_children = [
            child
            for child in obj.children.all()
            if child.is_active and child.show_in_menu and child.id not in visited
        ]
        active_children.sort(key=lambda c: (c.display_order, c.name))
        return MenuCategorySerializer(
            active_children,
            many=True,
            context={**self.context, "visited_ids": visited},
        ).data


class ProductImageSerializer(serializers.ModelSerializer):
    """Product image representation."""

    class Meta:
        model = ProductImage
        fields = ("id", "image", "alt_text", "is_primary", "sort_order", "created_at")
        read_only_fields = ("id", "created_at")


class PublicProductSerializer(serializers.ModelSerializer):
    """Storefront product serializer including category summary, brand, images, and availability."""

    category_name = serializers.CharField(source="category.name", read_only=True)
    category_slug = serializers.CharField(source="category.slug", read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    in_stock = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = (
            "id",
            "sku",
            "brand",
            "name",
            "slug",
            "description",
            "price",
            "category",
            "category_name",
            "category_slug",
            "in_stock",
            "images",
            "created_at",
        )
        read_only_fields = fields

    def get_in_stock(self, obj) -> bool:
        inventory = getattr(obj, "inventory", None)
        return bool(inventory is not None and inventory.quantity_on_hand > 0)


class AdminProductSerializer(serializers.ModelSerializer):
    """Staff serializer for creating and updating products."""

    slug = serializers.SlugField(required=False, allow_blank=True)
    category_name = serializers.CharField(source="category.name", read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    quantity_on_hand = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = (
            "id",
            "category",
            "category_name",
            "brand",
            "sku",
            "name",
            "slug",
            "description",
            "price",
            "is_active",
            "quantity_on_hand",
            "images",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "category_name", "quantity_on_hand", "images", "created_at", "updated_at")

    def validate_price(self, value):
        if value < Decimal("0.00"):
            raise serializers.ValidationError("Price must be greater than or equal to 0.00.")
        return value

    def validate_sku(self, value):
        return value.strip().upper()

    def validate(self, attrs):
        if not attrs.get("slug") and not self.instance:
            name = attrs.get("name", "")
            sku = attrs.get("sku", "")
            attrs["slug"] = slugify(f"{name}-{sku}")
        return attrs

    def get_quantity_on_hand(self, obj) -> int:
        inventory = getattr(obj, "inventory", None)
        return inventory.quantity_on_hand if inventory is not None else 0
