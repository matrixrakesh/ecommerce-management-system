from datetime import datetime
from decimal import Decimal

from django.db.models import Avg, Count, DecimalField, ExpressionWrapper, F, Sum
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsStaffUser
from apps.inventory.models import InventoryRecord
from apps.orders.models import Order


class SalesReportSerializer(serializers.Serializer):
    total_orders = serializers.IntegerField()
    cancelled_orders = serializers.IntegerField()
    total_revenue = serializers.DecimalField(max_digits=12, decimal_places=2)
    average_order_value = serializers.DecimalField(max_digits=12, decimal_places=2)


class OrderStatusBreakdownSerializer(serializers.Serializer):
    status = serializers.CharField()
    order_count = serializers.IntegerField()
    total_amount = serializers.DecimalField(max_digits=12, decimal_places=2)


class LowStockItemSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    sku = serializers.CharField()
    name = serializers.CharField()
    quantity_on_hand = serializers.IntegerField()


class InventoryReportSerializer(serializers.Serializer):
    total_skus = serializers.IntegerField()
    out_of_stock_count = serializers.IntegerField()
    low_stock_threshold = serializers.IntegerField()
    low_stock_count = serializers.IntegerField()
    total_units_on_hand = serializers.IntegerField()
    total_inventory_value = serializers.DecimalField(max_digits=14, decimal_places=2)
    low_stock_items = LowStockItemSerializer(many=True)


def _parse_date_range(request):
    qs = Order.objects.all()
    date_from = request.query_params.get("date_from")
    date_to = request.query_params.get("date_to")
    if date_from:
        dt = timezone.make_aware(datetime.strptime(date_from, "%Y-%m-%d"))
        qs = qs.filter(created_at__gte=dt)
    if date_to:
        dt = timezone.make_aware(
            datetime.strptime(date_to, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
        )
        qs = qs.filter(created_at__lte=dt)
    return qs


@extend_schema(tags=["Admin Reports"], responses={200: SalesReportSerializer})
class SalesSummaryReportView(APIView):
    """Read-only sales summary excluding cancelled orders."""

    permission_classes = [IsStaffUser]

    def get(self, request):
        try:
            qs = _parse_date_range(request)
        except ValueError:
            return Response(
                {"detail": "Invalid date format. Use YYYY-MM-DD."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        active_orders = qs.exclude(status=Order.Status.CANCELLED)
        cancelled_count = qs.filter(status=Order.Status.CANCELLED).count()
        agg = active_orders.aggregate(
            total_orders=Count("id"),
            total_revenue=Sum("total_amount"),
            average_order_value=Avg("total_amount"),
        )
        total_revenue = (agg["total_revenue"] or Decimal("0.00")).quantize(Decimal("0.01"))
        avg_val = (agg["average_order_value"] or Decimal("0.00")).quantize(Decimal("0.01"))

        payload = {
            "total_orders": agg["total_orders"] or 0,
            "cancelled_orders": cancelled_count,
            "total_revenue": f"{total_revenue:.2f}",
            "average_order_value": f"{avg_val:.2f}",
        }
        return Response(payload, status=status.HTTP_200_OK)


@extend_schema(tags=["Admin Reports"], responses={200: OrderStatusBreakdownSerializer(many=True)})
class OrdersStatusReportView(APIView):
    """Order count and total value grouped by status."""

    permission_classes = [IsStaffUser]

    def get(self, request):
        rows = (
            Order.objects.values("status")
            .annotate(order_count=Count("id"), total_amount=Sum("total_amount"))
            .order_by("status")
        )
        result = [
            {
                "status": row["status"],
                "order_count": row["order_count"],
                "total_amount": f"{(row['total_amount'] or Decimal('0.00')):.2f}",
            }
            for row in rows
        ]
        return Response(result, status=status.HTTP_200_OK)


@extend_schema(tags=["Admin Reports"], responses={200: InventoryReportSerializer})
class InventorySummaryReportView(APIView):
    """Inventory valuation and low-stock summary."""

    permission_classes = [IsStaffUser]

    def get(self, request):
        try:
            threshold = int(request.query_params.get("low_stock_threshold", 5))
            if threshold < 0:
                raise ValueError
        except ValueError:
            return Response(
                {"detail": "low_stock_threshold must be a non-negative integer."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        records = InventoryRecord.objects.select_related("product").all()
        agg = records.aggregate(
            total_skus=Count("id"),
            total_units=Sum("quantity_on_hand"),
            total_value=Sum(
                ExpressionWrapper(
                    F("quantity_on_hand") * F("product__price"),
                    output_field=DecimalField(max_digits=14, decimal_places=2),
                )
            ),
        )
        out_of_stock_count = records.filter(quantity_on_hand=0).count()
        low_stock_qs = records.filter(quantity_on_hand__lte=threshold).order_by(
            "quantity_on_hand", "product__sku"
        )
        low_stock_items = [
            {
                "product_id": rec.product_id,
                "sku": rec.product.sku,
                "name": rec.product.name,
                "quantity_on_hand": rec.quantity_on_hand,
            }
            for rec in low_stock_qs[:50]
        ]
        total_val = (agg["total_value"] or Decimal("0.00")).quantize(Decimal("0.01"))
        return Response(
            {
                "total_skus": agg["total_skus"] or 0,
                "out_of_stock_count": out_of_stock_count,
                "low_stock_threshold": threshold,
                "low_stock_count": low_stock_qs.count(),
                "total_units_on_hand": agg["total_units"] or 0,
                "total_inventory_value": f"{total_val:.2f}",
                "low_stock_items": low_stock_items,
            },
            status=status.HTTP_200_OK,
        )
