from decimal import Decimal

from django.db import IntegrityError, transaction

from apps.cart.models import Cart, CartItem
from apps.inventory.models import InventoryRecord
from apps.inventory.services import InsufficientStockError


class CartValidationError(Exception):
    """Raised when a product cannot be added or updated in the cart."""


def get_or_create_cart(user) -> Cart:
    try:
        with transaction.atomic():
            cart, _ = Cart.objects.get_or_create(user=user)
            return cart
    except IntegrityError:
        return Cart.objects.get(user=user)


def _available_stock(product) -> int:
    qty = (
        InventoryRecord.objects.filter(product=product)
        .values_list("quantity_on_hand", flat=True)
        .first()
    )
    return qty if qty is not None else 0


@transaction.atomic
def add_item_to_cart(*, user, product, quantity: int) -> CartItem:
    if quantity < 1:
        raise CartValidationError("Quantity must be at least 1.")
    if not product.is_active or not product.category.is_active:
        raise CartValidationError("This product is not currently available.")

    get_or_create_cart(user)
    cart = Cart.objects.select_for_update().get(user=user)
    existing = CartItem.objects.select_for_update().filter(cart=cart, product=product).first()
    target_quantity = (existing.quantity if existing else 0) + quantity

    available = _available_stock(product)
    if target_quantity > available:
        raise InsufficientStockError(product=product, available=available, requested=target_quantity)

    if existing:
        existing.quantity = target_quantity
        existing.save(update_fields=["quantity", "updated_at"])
        cart.save(update_fields=["updated_at"])
        return existing

    item = CartItem.objects.create(cart=cart, product=product, quantity=target_quantity)
    cart.save(update_fields=["updated_at"])
    return item


@transaction.atomic
def update_cart_item_quantity(*, item: CartItem, quantity: int) -> CartItem:
    if quantity < 1:
        raise CartValidationError("Quantity must be at least 1.")

    Cart.objects.select_for_update().get(pk=item.cart_id)
    locked_item = (
        CartItem.objects.select_for_update()
        .select_related("cart", "product__category")
        .get(pk=item.pk)
    )
    product = locked_item.product
    if not product.is_active or not product.category.is_active:
        raise CartValidationError("This product is not currently available.")

    available = _available_stock(product)
    if quantity > available:
        raise InsufficientStockError(product=product, available=available, requested=quantity)

    locked_item.quantity = quantity
    locked_item.save(update_fields=["quantity", "updated_at"])
    locked_item.cart.save(update_fields=["updated_at"])
    return locked_item


def compute_cart_totals(cart: Cart) -> tuple[int, Decimal]:
    """Compute item count and monetary subtotal on the backend."""
    total_qty = 0
    subtotal = Decimal("0.00")
    for item in cart.items.select_related("product"):
        total_qty += item.quantity
        subtotal += item.product.price * item.quantity
    return total_qty, subtotal.quantize(Decimal("0.01"))
