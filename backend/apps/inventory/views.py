from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsStaffUser
from apps.catalog.models import Product
from apps.inventory.models import InventoryRecord, StockMovement
from apps.inventory.serializers import (
    InventoryRecordSerializer,
    StockAdjustmentInputSerializer,
    StockMovementSerializer,
)
from apps.inventory.services import InvalidStockAdjustmentError, adjust_stock


@extend_schema(tags=["Admin Inventory"])
class AdminInventoryListView(generics.ListAPIView):
    """List current inventory levels for all products."""

    serializer_class = InventoryRecordSerializer
    permission_classes = [IsStaffUser]
    search_fields = ["product__sku", "product__name"]
    ordering_fields = ["quantity_on_hand", "updated_at", "product__sku"]
    ordering = ["product__sku"]

    def get_queryset(self):
        qs = InventoryRecord.objects.select_related("product").all()
        low_stock_threshold = self.request.query_params.get("low_stock_lte")
        if low_stock_threshold is not None:
            try:
                qs = qs.filter(quantity_on_hand__lte=int(low_stock_threshold))
            except ValueError:
                pass
        return qs


@extend_schema(tags=["Admin Inventory"])
class AdminInventoryDetailView(generics.RetrieveAPIView):
    """Retrieve a single product's inventory record by product_id."""

    serializer_class = InventoryRecordSerializer
    permission_classes = [IsStaffUser]

    def get_object(self):
        product = get_object_or_404(Product, pk=self.kwargs["product_id"])
        record, _ = InventoryRecord.objects.select_related("product").get_or_create(
            product=product, defaults={"quantity_on_hand": 0}
        )
        return record


@extend_schema(tags=["Admin Inventory"], request=StockAdjustmentInputSerializer, responses={200: InventoryRecordSerializer})
class AdminInventoryAdjustView(APIView):
    """Atomically adjust stock for a product and log a StockMovement."""

    permission_classes = [IsStaffUser]

    def post(self, request, product_id):
        product = get_object_or_404(Product, pk=product_id)
        serializer = StockAdjustmentInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            record = adjust_stock(
                product=product,
                quantity_delta=serializer.validated_data["quantity_delta"],
                reason=serializer.validated_data["reason"],
                actor=request.user,
                reference=serializer.validated_data["reference"],
            )
        except InvalidStockAdjustmentError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(InventoryRecordSerializer(record).data, status=status.HTTP_200_OK)


@extend_schema(tags=["Admin Inventory"])
class AdminStockMovementListView(generics.ListAPIView):
    """List stock movement audit history for a product."""

    serializer_class = StockMovementSerializer
    permission_classes = [IsStaffUser]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return StockMovement.objects.none()
        product = get_object_or_404(Product, pk=self.kwargs["product_id"])
        return StockMovement.objects.filter(inventory__product=product).select_related("created_by")
