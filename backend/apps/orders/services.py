from decimal import Decimal, InvalidOperation
import uuid

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.cart.models import Cart
from apps.customers.models import Address
from apps.inventory.models import InventoryRecord, StockMovement
from apps.inventory.services import InsufficientStockError, adjust_stock
from apps.orders.models import Order, OrderItem, OrderStatusHistory
from apps.orders.paypal import (
    PayPalAPIError,
    PayPalConfigurationError,
    capture_paypal_order,
    create_paypal_order,
    get_paypal_currency,
    is_paypal_configured,
)


class CheckoutValidationError(Exception):
    """Raised when cart, address, or product status prevents checkout."""


class InvalidOrderTransitionError(Exception):
    """Raised when an order status transition is not permitted."""


ALLOWED_ORDER_TRANSITIONS: dict[str, set[str]] = {
    Order.Status.PENDING: {Order.Status.CONFIRMED, Order.Status.CANCELLED},
    Order.Status.CONFIRMED: {Order.Status.PROCESSING, Order.Status.CANCELLED},
    Order.Status.PROCESSING: {Order.Status.SHIPPED, Order.Status.CANCELLED},
    Order.Status.SHIPPED: {Order.Status.DELIVERED},
    Order.Status.DELIVERED: set(),
    Order.Status.CANCELLED: set(),
}


def _generate_order_number() -> str:
    date_part = timezone.now().strftime("%Y%m%d")
    suffix = uuid.uuid4().hex[:8].upper()
    return f"ORD-{date_part}-{suffix}"


@transaction.atomic
def place_order(
    *,
    user,
    address_id: int,
    idempotency_key: str,
    payment_method: str = Order.PaymentMethod.COD,
) -> tuple[Order, bool]:
    """Atomically validate cart/stock, deduct inventory, snapshot order items, and clear cart."""
    normalized_key = (idempotency_key or "").strip()
    if not normalized_key:
        raise CheckoutValidationError("Idempotency key is required for checkout.")

    # Serialize concurrent checkouts for the same customer so idempotency checks perform
    # current reads against MySQL 8.0 InnoDB even under REPEATABLE READ.
    get_user_model().objects.select_for_update().get(pk=user.pk)

    existing = (
        Order.objects.select_for_update()
        .filter(user=user, idempotency_key=normalized_key)
        .prefetch_related("items", "status_history__changed_by")
        .first()
    )
    if existing is not None:
        return existing, False

    if payment_method not in Order.PaymentMethod.values:
        raise CheckoutValidationError("Unsupported payment method.")

    address = Address.objects.filter(pk=address_id, user=user).first()
    if address is None:
        raise CheckoutValidationError("Delivery address not found for this account.")

    cart = Cart.objects.select_for_update().filter(user=user).first()
    if cart is None:
        raise CheckoutValidationError("Your shopping cart is empty.")

    cart_items = list(
        cart.items.select_related("product", "product__category").order_by("product_id")
    )
    if not cart_items:
        raise CheckoutValidationError("Your shopping cart is empty.")

    for item in cart_items:
        if not item.product.is_active or not item.product.category.is_active:
            raise CheckoutValidationError(
                f"Product '{item.product.name}' ({item.product.sku}) is no longer available."
            )

    product_ids = [item.product_id for item in cart_items]
    locked_inventories = {
        rec.product_id: rec
        for rec in InventoryRecord.objects.select_for_update()
        .filter(product_id__in=product_ids)
        .order_by("product_id")
    }

    for item in cart_items:
        rec = locked_inventories.get(item.product_id)
        available = rec.quantity_on_hand if rec is not None else 0
        if available < item.quantity:
            raise InsufficientStockError(
                product=item.product,
                available=available,
                requested=item.quantity,
            )

    subtotal = Decimal("0.00")
    for item in cart_items:
        subtotal += (item.product.price * item.quantity).quantize(Decimal("0.01"))

    payment_status = Order.PaymentStatus.PENDING

    try:
        with transaction.atomic():
            order = Order.objects.create(
                order_number=_generate_order_number(),
                user=user,
                status=Order.Status.PENDING,
                payment_method=payment_method,
                payment_status=payment_status,
                subtotal=subtotal,
                total_amount=subtotal,
                shipping_address_snapshot=address.to_snapshot(),
                idempotency_key=normalized_key,
            )
    except IntegrityError:
        existing_race = (
            Order.objects.filter(user=user, idempotency_key=normalized_key)
            .prefetch_related("items", "status_history__changed_by")
            .first()
        )
        if existing_race is not None:
            return existing_race, False
        raise

    for item in cart_items:
        rec = locked_inventories[item.product_id]
        rec.quantity_on_hand -= item.quantity
        rec.save(update_fields=["quantity_on_hand", "updated_at"])

        StockMovement.objects.create(
            inventory=rec,
            quantity_delta=-item.quantity,
            reason=StockMovement.Reason.ORDER_PLACED,
            reference=order.order_number,
            created_by=user,
        )

        line_total = (item.product.price * item.quantity).quantize(Decimal("0.01"))
        OrderItem.objects.create(
            order=order,
            product=item.product,
            sku_snapshot=item.product.sku,
            name_snapshot=item.product.name,
            unit_price=item.product.price,
            quantity=item.quantity,
            line_total=line_total,
        )

    OrderStatusHistory.objects.create(
        order=order,
        old_status="",
        new_status=Order.Status.PENDING,
        changed_by=user,
        note=f"Order placed ({order.get_payment_method_display()})",
    )

    cart.items.all().delete()
    cart.save(update_fields=["updated_at"])

    return (
        Order.objects.prefetch_related("items", "status_history__changed_by").get(pk=order.pk),
        True,
    )


@transaction.atomic
def transition_order_status(*, order: Order, new_status: str, actor, note: str = "") -> Order:
    """Validate and apply an order status transition, restoring stock on cancellation."""
    locked_order = (
        Order.objects.select_for_update()
        .prefetch_related("items__product")
        .get(pk=order.pk)
    )

    allowed = ALLOWED_ORDER_TRANSITIONS.get(locked_order.status, set())
    if new_status not in allowed:
        raise InvalidOrderTransitionError(
            f"Cannot transition order from '{locked_order.status}' to '{new_status}'."
        )

    old_status = locked_order.status
    if new_status == Order.Status.CANCELLED:
        for item in locked_order.items.all():
            if item.product is not None:
                adjust_stock(
                    product=item.product,
                    quantity_delta=item.quantity,
                    reason=StockMovement.Reason.ORDER_CANCELLED,
                    actor=actor,
                    reference=locked_order.order_number,
                )

    locked_order.status = new_status
    locked_order.save(update_fields=["status", "updated_at"])

    OrderStatusHistory.objects.create(
        order=locked_order,
        old_status=old_status,
        new_status=new_status,
        changed_by=actor,
        note=note,
    )

    return Order.objects.prefetch_related("items", "status_history__changed_by").get(
        pk=locked_order.pk
    )


def initiate_paypal_checkout(
    *,
    user,
    address_id: int,
    idempotency_key: str,
    payment_method: str,
) -> dict:
    """Create local pending order (short DB tx), then call PayPal outside DB locks."""
    if payment_method not in (Order.PaymentMethod.PAYPAL_STANDARD, Order.PaymentMethod.PAYPAL_EXPRESS):
        raise CheckoutValidationError("Invalid PayPal payment method.")

    if not is_paypal_configured():
        raise PayPalConfigurationError(
            "PayPal is not configured. Set PAYPAL_CLIENT_ID and PAYPAL_CLIENT_SECRET in .env."
        )

    # Phase 1: Short atomic DB transaction reserves/deducts stock and releases locks before HTTP I/O.
    order, _ = place_order(
        user=user,
        address_id=address_id,
        idempotency_key=idempotency_key,
        payment_method=payment_method,
    )

    if order.paypal_order_id:
        return {
            "order": order,
            "paypal_order_id": order.paypal_order_id,
            "approve_url": "",
        }

    frontend_base = getattr(settings, "FRONTEND_BASE_URL", "http://localhost:5173").rstrip("/")
    return_url = ""
    cancel_url = ""
    if payment_method == Order.PaymentMethod.PAYPAL_STANDARD:
        return_url = f"{frontend_base}/checkout/paypal-return?order_id={order.id}"
        cancel_url = f"{frontend_base}/checkout/paypal-return?order_id={order.id}&cancelled=1"

    # Phase 2: External PayPal REST call runs outside any database transaction or row lock.
    try:
        pp = create_paypal_order(order=order, return_url=return_url, cancel_url=cancel_url)
        if not pp.get("paypal_order_id"):
            raise PayPalAPIError("PayPal did not return an order ID.")
    except Exception:
        # Compensate: restore deducted inventory and cancel the unpaid order.
        cancel_paypal_checkout(user=user, order_id=order.id)
        raise

    # Phase 3: Short DB update persisting the PayPal order reference.
    Order.objects.filter(pk=order.pk).update(
        paypal_order_id=pp["paypal_order_id"],
        updated_at=timezone.now(),
    )
    order.paypal_order_id = pp["paypal_order_id"]

    return {
        "order": order,
        "paypal_order_id": pp["paypal_order_id"],
        "approve_url": pp.get("approve_url", ""),
    }


def _verify_paypal_capture_result(*, order: Order, paypal_order_id: str, result: dict) -> None:
    """Validate PayPal capture payload amount, currency, order ID, purchase unit, and merchant."""
    if result.get("paypal_order_id") != paypal_order_id:
        raise PayPalAPIError("PayPal capture response order ID mismatch.")

    if result.get("status") != "COMPLETED":
        raise PayPalAPIError(
            f"PayPal capture status was '{result.get('status')}', expected COMPLETED."
        )

    expected_currency = get_paypal_currency()
    actual_currency = (result.get("currency_code") or "").strip().upper()
    if actual_currency != expected_currency:
        raise PayPalAPIError(
            f"PayPal currency mismatch: expected '{expected_currency}', got '{actual_currency}'."
        )

    raw_amount = result.get("captured_amount", "")
    try:
        actual_amount = Decimal(str(raw_amount)).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise PayPalAPIError("PayPal capture response missing valid captured amount.") from exc

    expected_amount = order.total_amount.quantize(Decimal("0.01"))
    if actual_amount != expected_amount:
        raise PayPalAPIError(
            f"PayPal captured amount mismatch: expected {expected_amount}, got {actual_amount}."
        )

    expected_merchant = getattr(settings, "PAYPAL_MERCHANT_ID", "").strip()
    if expected_merchant:
        actual_merchant = (result.get("merchant_id") or "").strip()
        if actual_merchant != expected_merchant:
            raise PayPalAPIError("PayPal capture merchant account mismatch.")

    custom_id = (result.get("custom_id") or "").strip()
    if custom_id and custom_id != str(order.id):
        raise PayPalAPIError("PayPal capture custom_id does not match local order.")

    reference_id = (result.get("reference_id") or "").strip()
    if reference_id and reference_id != order.order_number:
        raise PayPalAPIError("PayPal capture reference_id does not match local order.")


def complete_paypal_capture(*, user, order_id: int, paypal_order_id: str) -> Order:
    """Capture an approved PayPal order, verify payload, and mark local order confirmed/paid."""
    order = Order.objects.filter(pk=order_id, user=user).first()
    if order is None:
        raise CheckoutValidationError("Order not found.")

    if order.payment_status == Order.PaymentStatus.PAID:
        return Order.objects.prefetch_related("items", "status_history__changed_by").get(pk=order.pk)

    if order.status == Order.Status.CANCELLED or order.payment_status == Order.PaymentStatus.FAILED:
        raise InvalidOrderTransitionError(
            "Cancelled or failed PayPal orders cannot be captured."
        )

    if order.paypal_order_id != paypal_order_id:
        raise CheckoutValidationError("PayPal order ID mismatch.")

    result = capture_paypal_order(paypal_order_id)
    _verify_paypal_capture_result(order=order, paypal_order_id=paypal_order_id, result=result)

    with transaction.atomic():
        locked = Order.objects.select_for_update().get(pk=order.pk)
        if locked.payment_status == Order.PaymentStatus.PAID:
            return Order.objects.prefetch_related("items", "status_history__changed_by").get(
                pk=locked.pk
            )
        if locked.status == Order.Status.CANCELLED or locked.payment_status == Order.PaymentStatus.FAILED:
            raise InvalidOrderTransitionError(
                "Order was cancelled before PayPal capture could be recorded."
            )
        old_status = locked.status
        locked.payment_status = Order.PaymentStatus.PAID
        locked.paypal_capture_id = result.get("capture_id", "")
        if locked.status == Order.Status.PENDING:
            locked.status = Order.Status.CONFIRMED
        locked.save(update_fields=["payment_status", "paypal_capture_id", "status", "updated_at"])

        OrderStatusHistory.objects.create(
            order=locked,
            old_status=old_status,
            new_status=locked.status,
            changed_by=user,
            note=f"PayPal payment captured ({locked.paypal_capture_id or paypal_order_id})",
        )

    return Order.objects.prefetch_related("items", "status_history__changed_by").get(pk=order.pk)


@transaction.atomic
def cancel_paypal_checkout(*, user, order_id: int) -> Order:
    """Lock and cancel a pending PayPal order, restoring inventory if payment was abandoned."""
    locked = Order.objects.select_for_update().filter(pk=order_id, user=user).first()
    if locked is None:
        raise CheckoutValidationError("Order not found.")

    if locked.status == Order.Status.CANCELLED:
        return Order.objects.prefetch_related("items", "status_history__changed_by").get(pk=locked.pk)

    if locked.status != Order.Status.PENDING or locked.payment_status == Order.PaymentStatus.PAID:
        raise InvalidOrderTransitionError("Only unpaid pending PayPal orders can be cancelled.")

    locked.payment_status = Order.PaymentStatus.FAILED
    locked.save(update_fields=["payment_status", "updated_at"])
    return transition_order_status(
        order=locked,
        new_status=Order.Status.CANCELLED,
        actor=user,
        note="PayPal checkout cancelled by customer",
    )
