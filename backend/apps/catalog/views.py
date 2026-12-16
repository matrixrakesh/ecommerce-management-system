from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.accounts.permissions import IsStaffUser
from apps.catalog.filters import ProductFilter
from apps.catalog.models import Category, Product, ProductImage
from apps.catalog.serializers import (
    AdminProductSerializer,
    CategorySerializer,
    MenuCategorySerializer,
    ProductImageSerializer,
    PublicProductSerializer,
)


class PublicCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """Public read-only endpoints for active categories and hierarchical navigation menu."""

    serializer_class = CategorySerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    pagination_class = None

    def get_queryset(self):
        return Category.objects.filter(is_active=True).select_related("parent").order_by(
            "display_order", "name"
        )

    @extend_schema(responses={200: MenuCategorySerializer(many=True)})
    @action(detail=False, methods=["get"], url_path="menu")
    def menu(self, request):
        roots = (
            Category.objects.filter(parent__isnull=True, is_active=True, show_in_menu=True)
            .prefetch_related("children__children")
            .order_by("display_order", "name")
        )
        return Response(MenuCategorySerializer(roots, many=True).data, status=status.HTTP_200_OK)


class PublicProductViewSet(viewsets.ReadOnlyModelViewSet):
    """Public read-only endpoints for active products in active categories."""

    serializer_class = PublicProductSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    filterset_class = ProductFilter
    search_fields = ["name", "brand", "sku", "description", "category__name"]
    ordering_fields = ["price", "name", "created_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        return (
            Product.objects.filter(is_active=True, category__is_active=True)
            .select_related("category", "inventory")
            .prefetch_related("images")
        )

    @extend_schema(responses={200: {"type": "array", "items": {"type": "string"}}})
    @action(detail=False, methods=["get"], url_path="brands")
    def brands(self, request):
        brands = (
            self.get_queryset()
            .exclude(brand="")
            .values_list("brand", flat=True)
            .distinct()
            .order_by("brand")
        )
        return Response(list(brands), status=status.HTTP_200_OK)


@extend_schema(tags=["Admin Categories"])
class AdminCategoryViewSet(viewsets.ModelViewSet):
    """Staff-only CRUD for product categories."""

    serializer_class = CategorySerializer
    permission_classes = [IsStaffUser]
    pagination_class = None
    search_fields = ["name", "slug"]
    ordering_fields = ["display_order", "name", "created_at"]

    def get_queryset(self):
        return Category.objects.all().select_related("parent").order_by("display_order", "name")


@extend_schema(tags=["Admin Products"])
class AdminProductViewSet(viewsets.ModelViewSet):
    """Staff-only CRUD and image upload for products."""

    serializer_class = AdminProductSerializer
    permission_classes = [IsStaffUser]
    filterset_class = ProductFilter
    search_fields = ["sku", "brand", "name", "description"]
    ordering_fields = ["price", "name", "created_at", "sku"]

    def get_queryset(self):
        return (
            Product.objects.all()
            .select_related("category", "inventory")
            .prefetch_related("images")
            .order_by("-created_at", "id")
        )

    @extend_schema(request=ProductImageSerializer, responses={201: ProductImageSerializer})
    @action(
        detail=True,
        methods=["post"],
        url_path="images",
        parser_classes=[MultiPartParser, FormParser],
    )
    def upload_image(self, request, pk=None):
        product = self.get_object()
        serializer = ProductImageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(product=product)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["delete"], url_path=r"images/(?P<image_id>\d+)")
    def delete_image(self, request, pk=None, image_id=None):
        product = self.get_object()
        image = get_object_or_404(ProductImage, pk=image_id, product=product)
        image.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
