from django.conf import settings
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsStaffUser
from apps.inventory.services import InsufficientStockError
from apps.orders.models import Order
from apps.orders.paypal import (
    PayPalAPIError,
    PayPalConfigurationError,
    get_paypal_currency,
    is_paypal_configured,
)
from apps.orders.serializers import (
    CheckoutInputSerializer,
    OrderSerializer,
    OrderStatusUpdateSerializer,
    PayPalCancelSerializer,
    PayPalCaptureSerializer,
    PayPalCreateSerializer,
)
from apps.orders.services import (
    CheckoutValidationError,
    InvalidOrderTransitionError,
    cancel_paypal_checkout,
    complete_paypal_capture,
    initiate_paypal_checkout,
    place_order,
    transition_order_status,
)


def _resolve_idempotency_key(request, serializer) -> str:
    header_key = (request.headers.get("Idempotency-Key") or "").strip()
    body_key = (serializer.validated_data.get("idempotency_key") or "").strip()
    key = header_key or body_key
    if not key:
        raise CheckoutValidationError(
            "Idempotency-Key header or idempotency_key field is required."
        )
    if len(key) > 64:
        raise CheckoutValidationError("Idempotency key must be 64 characters or fewer.")
    return key


class CustomerOrderListCreateView(generics.ListCreateAPIView):
    """List customer's own orders or place a new order from active cart."""

    permission_classes = [IsAuthenticated]
    serializer_class = OrderSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Order.objects.none()
        return (
            Order.objects.filter(user=self.request.user)
            .select_related("user")
            .prefetch_related("items", "status_history__changed_by")
        )

    @extend_schema(request=CheckoutInputSerializer, responses={201: OrderSerializer, 200: OrderSerializer})
    def create(self, request, *args, **kwargs):
        serializer = CheckoutInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            idempotency_key = _resolve_idempotency_key(request, serializer)
            order, created = place_order(
                user=request.user,
                address_id=serializer.validated_data["address_id"],
                idempotency_key=idempotency_key,
                payment_method=serializer.validated_data["payment_method"],
            )
        except CheckoutValidationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except InsufficientStockError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)

        resp_status = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(OrderSerializer(order).data, status=resp_status)


class CustomerOrderDetailView(generics.RetrieveAPIView):
    """Retrieve a single order owned by the customer (or any order for staff)."""

    permission_classes = [IsAuthenticated]
    serializer_class = OrderSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Order.objects.none()
        qs = Order.objects.select_related("user").prefetch_related(
            "items", "status_history__changed_by"
        )
        if self.request.user.is_staff:
            return qs
        return qs.filter(user=self.request.user)


@extend_schema(tags=["Admin Orders"])
class AdminOrderListView(generics.ListAPIView):
    """Staff-only listing and filtering of all orders."""

    permission_classes = [IsStaffUser]
    serializer_class = OrderSerializer
    filterset_fields = ["status", "payment_status"]
    search_fields = ["order_number", "user__email"]
    ordering_fields = ["created_at", "total_amount", "status"]

    def get_queryset(self):
        return (
            Order.objects.select_related("user")
            .prefetch_related("items", "status_history__changed_by")
            .order_by("-created_at", "-id")
        )


@extend_schema(tags=["Admin Orders"])
class AdminOrderDetailView(generics.RetrieveAPIView):
    """Staff-only order detail view."""

    permission_classes = [IsStaffUser]
    serializer_class = OrderSerializer
    queryset = Order.objects.select_related("user").prefetch_related(
        "items", "status_history__changed_by"
    )


@extend_schema(
    tags=["Admin Orders"],
    request=OrderStatusUpdateSerializer,
    responses={200: OrderSerializer},
)
class AdminOrderStatusUpdateView(APIView):
    """Staff-only order status transition endpoint."""

    permission_classes = [IsStaffUser]

    def patch(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        serializer = OrderStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            updated = transition_order_status(
                order=order,
                new_status=serializer.validated_data["status"],
                actor=request.user,
                note=serializer.validated_data["note"],
            )
        except InvalidOrderTransitionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)

        return Response(OrderSerializer(updated).data, status=status.HTTP_200_OK)


class PayPalConfigView(APIView):
    """Expose public PayPal JS SDK client ID and mode (never the secret)."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        responses={
            200: {
                "type": "object",
                "properties": {
                    "configured": {"type": "boolean"},
                    "client_id": {"type": "string"},
                    "mode": {"type": "string"},
                    "currency": {"type": "string"},
                },
            }
        }
    )
    def get(self, request):
        configured = is_paypal_configured()
        return Response(
            {
                "configured": configured,
                "client_id": settings.PAYPAL_CLIENT_ID if configured else "",
                "mode": settings.PAYPAL_MODE,
                "currency": get_paypal_currency(),
            },
            status=status.HTTP_200_OK,
        )


class PayPalOrderCreateView(APIView):
    """Initiate a PayPal Standard or PayPal Express Checkout order."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=PayPalCreateSerializer,
        responses={
            201: {
                "type": "object",
                "properties": {
                    "order": {"type": "object"},
                    "paypal_order_id": {"type": "string"},
                    "approve_url": {"type": "string"},
                },
            }
        },
    )
    def post(self, request):
        serializer = PayPalCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            idempotency_key = _resolve_idempotency_key(request, serializer)
            result = initiate_paypal_checkout(
                user=request.user,
                address_id=serializer.validated_data["address_id"],
                idempotency_key=idempotency_key,
                payment_method=serializer.validated_data["payment_method"],
            )
        except PayPalConfigurationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except PayPalAPIError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        except CheckoutValidationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except InsufficientStockError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)

        return Response(
            {
                "order": OrderSerializer(result["order"]).data,
                "paypal_order_id": result["paypal_order_id"],
                "approve_url": result["approve_url"],
            },
            status=status.HTTP_201_CREATED,
        )


class PayPalOrderCaptureView(APIView):
    """Capture an approved PayPal order and confirm the local order."""

    permission_classes = [IsAuthenticated]

    @extend_schema(request=PayPalCaptureSerializer, responses={200: OrderSerializer})
    def post(self, request):
        serializer = PayPalCaptureSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            order = complete_paypal_capture(
                user=request.user,
                order_id=serializer.validated_data["order_id"],
                paypal_order_id=serializer.validated_data["paypal_order_id"],
            )
        except CheckoutValidationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except InvalidOrderTransitionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        except PayPalConfigurationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except PayPalAPIError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        return Response(OrderSerializer(order).data, status=status.HTTP_200_OK)


class PayPalOrderCancelView(APIView):
    """Cancel an unpaid pending PayPal order and restore reserved stock."""

    permission_classes = [IsAuthenticated]

    @extend_schema(request=PayPalCancelSerializer, responses={200: OrderSerializer})
    def post(self, request):
        serializer = PayPalCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            order = cancel_paypal_checkout(
                user=request.user,
                order_id=serializer.validated_data["order_id"],
            )
        except CheckoutValidationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except InvalidOrderTransitionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)

        return Response(OrderSerializer(order).data, status=status.HTTP_200_OK)
