from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cart.models import Cart, CartItem
from apps.cart.serializers import (
    AddCartItemSerializer,
    CartSerializer,
    UpdateCartItemSerializer,
)
from apps.cart.services import (
    CartValidationError,
    add_item_to_cart,
    get_or_create_cart,
    update_cart_item_quantity,
)
from apps.catalog.models import Product
from apps.inventory.services import InsufficientStockError


def _load_cart_for_response(user) -> Cart:
    cart = get_or_create_cart(user)
    return (
        Cart.objects.prefetch_related("items__product__category", "items__product__inventory")
        .get(pk=cart.pk)
    )


class CartDetailView(APIView):
    """Retrieve the authenticated customer's cart."""

    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: CartSerializer})
    def get(self, request):
        cart = _load_cart_for_response(request.user)
        return Response(CartSerializer(cart).data, status=status.HTTP_200_OK)


class CartItemCreateView(APIView):
    """Add an active product to the authenticated customer's cart."""

    permission_classes = [IsAuthenticated]

    @extend_schema(request=AddCartItemSerializer, responses={201: CartSerializer})
    def post(self, request):
        serializer = AddCartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        product = get_object_or_404(
            Product.objects.select_related("category", "inventory"),
            pk=serializer.validated_data["product_id"],
        )
        try:
            add_item_to_cart(
                user=request.user,
                product=product,
                quantity=serializer.validated_data["quantity"],
            )
        except CartValidationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except InsufficientStockError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)

        cart = _load_cart_for_response(request.user)
        return Response(CartSerializer(cart).data, status=status.HTTP_201_CREATED)


class CartItemDetailView(APIView):
    """Update quantity or remove a line item from the customer's own cart."""

    permission_classes = [IsAuthenticated]

    def _get_owned_item(self, request, item_id: int) -> CartItem:
        return get_object_or_404(
            CartItem.objects.select_related("cart", "product__category", "product__inventory"),
            pk=item_id,
            cart__user=request.user,
        )

    @extend_schema(request=UpdateCartItemSerializer, responses={200: CartSerializer})
    def patch(self, request, item_id):
        item = self._get_owned_item(request, item_id)
        serializer = UpdateCartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            update_cart_item_quantity(item=item, quantity=serializer.validated_data["quantity"])
        except CartValidationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except InsufficientStockError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)

        cart = _load_cart_for_response(request.user)
        return Response(CartSerializer(cart).data, status=status.HTTP_200_OK)

    @extend_schema(responses={204: None})
    def delete(self, request, item_id):
        item = self._get_owned_item(request, item_id)
        cart = item.cart
        item.delete()
        cart.save(update_fields=["updated_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)
