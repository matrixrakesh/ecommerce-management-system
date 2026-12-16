from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.db import close_old_connections
from django.urls import reverse
from rest_framework.test import APIClient

from apps.cart.services import add_item_to_cart
from apps.catalog.models import Category, Product
from apps.customers.models import Address
from apps.inventory.models import InventoryRecord, StockMovement
from apps.inventory.services import InsufficientStockError, adjust_stock
from apps.orders.models import Order
from apps.orders.paypal import PayPalAPIError
from apps.orders.services import place_order

User = get_user_model()


def _create_address(user):
    return Address.objects.create(
        user=user,
        label="Home",
        recipient_name="Test Buyer",
        line1="123 Market St",
        city="Seattle",
        state="WA",
        postal_code="98101",
        country="USA",
        is_default=True,
    )


@pytest.mark.django_db
def test_checkout_creates_snapshots_deducts_stock_and_is_idempotent():
    cat = Category.objects.create(name="Keyboards", slug="keyboards")
    prod = Product.objects.create(
        category=cat, sku="KB-PRO", name="Pro Keyboard", price=Decimal("100.00")
    )
    adjust_stock(product=prod, quantity_delta=10, reason=StockMovement.Reason.RESTOCK)

    buyer = User.objects.create_user(email="buyer@example.com", password="StrongPassword123!")
    addr = _create_address(buyer)
    add_item_to_cart(user=buyer, product=prod, quantity=2)

    client = APIClient()
    client.force_authenticate(user=buyer)

    checkout_url = reverse("customer-order-list")
    res1 = client.post(
        checkout_url,
        {"address_id": addr.id, "idempotency_key": "req-key-1"},
        format="json",
    )
    assert res1.status_code == 201
    order_data = res1.json()
    assert order_data["total_amount"] == "200.00"
    assert order_data["items"][0]["sku_snapshot"] == "KB-PRO"
    assert order_data["items"][0]["unit_price"] == "100.00"
    assert len(order_data["status_history"]) == 1

    # Stock deducted & cart cleared
    assert InventoryRecord.objects.get(product=prod).quantity_on_hand == 8
    assert client.get(reverse("cart-detail")).json()["item_count"] == 0

    # Retrying with same idempotency_key returns existing order without deducting stock again
    res2 = client.post(
        checkout_url,
        {"address_id": addr.id, "idempotency_key": "req-key-1"},
        format="json",
    )
    assert res2.status_code == 200
    assert res2.json()["id"] == order_data["id"]
    assert InventoryRecord.objects.get(product=prod).quantity_on_hand == 8

    # Product price change does not alter historical OrderItem snapshot
    prod.price = Decimal("149.99")
    prod.save()
    detail_res = client.get(reverse("customer-order-detail", kwargs={"pk": order_data["id"]}))
    assert detail_res.status_code == 200
    assert detail_res.json()["items"][0]["unit_price"] == "100.00"


@pytest.mark.django_db
def test_checkout_rolls_back_when_one_item_has_insufficient_stock():
    cat = Category.objects.create(name="Gear", slug="gear")
    p1 = Product.objects.create(category=cat, sku="ITEM-1", name="Item 1", price=Decimal("20.00"))
    p2 = Product.objects.create(category=cat, sku="ITEM-2", name="Item 2", price=Decimal("30.00"))
    adjust_stock(product=p1, quantity_delta=5, reason=StockMovement.Reason.RESTOCK)
    adjust_stock(product=p2, quantity_delta=3, reason=StockMovement.Reason.RESTOCK)

    buyer = User.objects.create_user(email="rollback@example.com", password="StrongPassword123!")
    addr = _create_address(buyer)
    add_item_to_cart(user=buyer, product=p1, quantity=2)
    add_item_to_cart(user=buyer, product=p2, quantity=3)

    # Reduce p2 stock after adding to cart so checkout sees insufficient stock
    adjust_stock(product=p2, quantity_delta=-2, reason=StockMovement.Reason.ADJUSTMENT)

    client = APIClient()
    client.force_authenticate(user=buyer)
    res = client.post(
        reverse("customer-order-list"),
        {"address_id": addr.id, "idempotency_key": "fail-key"},
        format="json",
    )
    assert res.status_code == 409
    assert Order.objects.count() == 0
    # p1 was NOT deducted because the transaction rolled back
    assert InventoryRecord.objects.get(product=p1).quantity_on_hand == 5
    assert InventoryRecord.objects.get(product=p2).quantity_on_hand == 1


@pytest.mark.django_db
def test_order_status_transitions_cancellation_restock_and_permissions():
    cat = Category.objects.create(name="Audio", slug="audio")
    prod = Product.objects.create(category=cat, sku="HP-1", name="Headphones", price=Decimal("60.00"))
    adjust_stock(product=prod, quantity_delta=4, reason=StockMovement.Reason.RESTOCK)

    buyer = User.objects.create_user(email="buyer@example.com", password="StrongPassword123!")
    other = User.objects.create_user(email="other@example.com", password="StrongPassword123!")
    staff = User.objects.create_user(
        email="staff@example.com", password="StrongPassword123!", is_staff=True
    )
    addr = _create_address(buyer)
    add_item_to_cart(user=buyer, product=prod, quantity=2)
    order, _ = place_order(user=buyer, address_id=addr.id, idempotency_key="ord-trans-1")
    assert InventoryRecord.objects.get(product=prod).quantity_on_hand == 2

    # Other customer gets 404 on buyer's order
    other_client = APIClient()
    other_client.force_authenticate(user=other)
    assert (
        other_client.get(reverse("customer-order-detail", kwargs={"pk": order.id})).status_code
        == 404
    )

    # Customer cannot transition status via admin endpoint (403)
    buyer_client = APIClient()
    buyer_client.force_authenticate(user=buyer)
    assert (
        buyer_client.patch(
            reverse("admin-order-status", kwargs={"pk": order.id}),
            {"status": "confirmed"},
            format="json",
        ).status_code
        == 403
    )

    staff_client = APIClient()
    staff_client.force_authenticate(user=staff)

    # Invalid jump pending -> shipped returns 409
    bad_jump = staff_client.patch(
        reverse("admin-order-status", kwargs={"pk": order.id}),
        {"status": "shipped"},
        format="json",
    )
    assert bad_jump.status_code == 409

    # Valid transition pending -> confirmed -> cancelled restores stock
    assert (
        staff_client.patch(
            reverse("admin-order-status", kwargs={"pk": order.id}),
            {"status": "confirmed", "note": "Verified payment"},
            format="json",
        ).status_code
        == 200
    )
    cancel_res = staff_client.patch(
        reverse("admin-order-status", kwargs={"pk": order.id}),
        {"status": "cancelled", "note": "Customer requested cancel"},
        format="json",
    )
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "cancelled"
    assert len(cancel_res.json()["status_history"]) == 3
    assert InventoryRecord.objects.get(product=prod).quantity_on_hand == 4


@pytest.mark.django_db(transaction=True)
def test_concurrent_checkout_for_last_unit_allows_only_one_winner():
    cat = Category.objects.create(name="Limited", slug="limited")
    prod = Product.objects.create(
        category=cat, sku="LAST-1", name="Limited Edition", price=Decimal("99.00")
    )
    adjust_stock(product=prod, quantity_delta=1, reason=StockMovement.Reason.RESTOCK)

    u1 = User.objects.create_user(email="race1@example.com", password="StrongPassword123!")
    u2 = User.objects.create_user(email="race2@example.com", password="StrongPassword123!")
    a1 = _create_address(u1)
    a2 = _create_address(u2)
    add_item_to_cart(user=u1, product=prod, quantity=1)
    add_item_to_cart(user=u2, product=prod, quantity=1)

    def attempt(user, addr_id, key):
        close_old_connections()
        try:
            place_order(user=user, address_id=addr_id, idempotency_key=key)
            return "success"
        except InsufficientStockError:
            return "insufficient"
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(attempt, u1, a1.id, "race-key-1")
        f2 = pool.submit(attempt, u2, a2.id, "race-key-2")
        outcomes = sorted([f1.result(), f2.result()])

    assert outcomes == ["insufficient", "success"]
    assert InventoryRecord.objects.get(product=prod).quantity_on_hand == 0
    assert Order.objects.count() == 1


@pytest.mark.django_db
def test_orders_cors_preflight_allows_idempotency_key_header(client):
    response = client.options(
        reverse("customer-order-list"),
        HTTP_ORIGIN="http://localhost:5173",
        HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
        HTTP_ACCESS_CONTROL_REQUEST_HEADERS="authorization,content-type,idempotency-key",
    )
    assert response.status_code == 200
    allow_headers = response.headers.get("Access-Control-Allow-Headers", "").lower()
    assert "idempotency-key" in allow_headers


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("method", "expected_payment_status"),
    [
        ("cod", "pending"),
        ("paypal_standard", "pending"),
        ("paypal_express", "pending"),
    ],
)
def test_checkout_supports_cod_paypal_standard_and_paypal_express(method, expected_payment_status):
    cat = Category.objects.create(name="Bags", slug="bags")
    prod = Product.objects.create(category=cat, sku=f"BAG-{method}", name="Tote", price=Decimal("45.00"))
    adjust_stock(product=prod, quantity_delta=5, reason=StockMovement.Reason.RESTOCK)

    buyer = User.objects.create_user(email=f"{method}@example.com", password="StrongPassword123!")
    addr = _create_address(buyer)
    add_item_to_cart(user=buyer, product=prod, quantity=1)

    client = APIClient()
    client.force_authenticate(user=buyer)
    res = client.post(
        reverse("customer-order-list"),
        {
            "address_id": addr.id,
            "payment_method": method,
            "idempotency_key": f"pm-{method}",
        },
        format="json",
    )
    assert res.status_code == 201
    assert res.json()["payment_method"] == method
    assert res.json()["payment_status"] == expected_payment_status


@pytest.mark.django_db
def test_paypal_create_capture_and_cancel_flow(settings):
    settings.PAYPAL_CLIENT_ID = "sb-client-id"
    settings.PAYPAL_CLIENT_SECRET = "sb-client-secret"
    settings.PAYPAL_MODE = "sandbox"

    cat = Category.objects.create(name="Watches", slug="watches")
    prod = Product.objects.create(category=cat, sku="WT-1", name="Chronograph", price=Decimal("120.00"))
    adjust_stock(product=prod, quantity_delta=5, reason=StockMovement.Reason.RESTOCK)

    buyer = User.objects.create_user(email="ppbuyer@example.com", password="StrongPassword123!")
    addr = _create_address(buyer)
    add_item_to_cart(user=buyer, product=prod, quantity=1)

    client = APIClient()
    cfg = client.get(reverse("paypal-config"))
    assert cfg.status_code == 200
    assert cfg.json()["configured"] is True
    assert cfg.json()["client_id"] == "sb-client-id"

    client.force_authenticate(user=buyer)
    with patch("apps.orders.services.create_paypal_order") as mock_create:
        mock_create.return_value = {
            "paypal_order_id": "PP-ORD-12345",
            "status": "PAYER_ACTION_REQUIRED",
            "approve_url": "https://www.sandbox.paypal.com/checkoutnow?token=PP-ORD-12345",
        }
        create_res = client.post(
            reverse("paypal-order-create"),
            {
                "address_id": addr.id,
                "payment_method": "paypal_standard",
                "idempotency_key": "pp-create-1",
            },
            format="json",
        )
    assert create_res.status_code == 201
    create_body = create_res.json()
    assert create_body["paypal_order_id"] == "PP-ORD-12345"
    assert "sandbox.paypal.com" in create_body["approve_url"]
    order_id = create_body["order"]["id"]
    assert InventoryRecord.objects.get(product=prod).quantity_on_hand == 4

    with patch("apps.orders.services.capture_paypal_order") as mock_capture:
        mock_capture.return_value = {
            "paypal_order_id": "PP-ORD-12345",
            "status": "COMPLETED",
            "capture_id": "CAP-999",
            "captured_amount": "120.00",
            "currency_code": "USD",
            "merchant_id": "",
            "custom_id": str(order_id),
            "reference_id": create_body["order"]["order_number"],
        }
        cap_res = client.post(
            reverse("paypal-order-capture"),
            {"order_id": order_id, "paypal_order_id": "PP-ORD-12345"},
            format="json",
        )
    assert cap_res.status_code == 200
    assert cap_res.json()["status"] == "confirmed"
    assert cap_res.json()["payment_status"] == "paid"
    assert cap_res.json()["paypal_capture_id"] == "CAP-999"

    # Cancellation of a pending PayPal order restores stock
    add_item_to_cart(user=buyer, product=prod, quantity=1)
    with patch("apps.orders.services.create_paypal_order") as mock_create2:
        mock_create2.return_value = {
            "paypal_order_id": "PP-ORD-67890",
            "status": "CREATED",
            "approve_url": "",
        }
        create_res2 = client.post(
            reverse("paypal-order-create"),
            {
                "address_id": addr.id,
                "payment_method": "paypal_express",
                "idempotency_key": "pp-create-2",
            },
            format="json",
        )
    order_id2 = create_res2.json()["order"]["id"]
    assert InventoryRecord.objects.get(product=prod).quantity_on_hand == 3

    cancel_res = client.post(
        reverse("paypal-order-cancel"),
        {"order_id": order_id2},
        format="json",
    )
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "cancelled"
    assert cancel_res.json()["payment_status"] == "failed"
    assert InventoryRecord.objects.get(product=prod).quantity_on_hand == 4


@pytest.mark.django_db
def test_paypal_create_failure_compensates_and_restores_stock(settings):
    settings.PAYPAL_CLIENT_ID = "sb-client-id"
    settings.PAYPAL_CLIENT_SECRET = "sb-client-secret"

    cat = Category.objects.create(name="Accessories", slug="acc-pp")
    prod = Product.objects.create(category=cat, sku="PP-FAIL", name="Scarf", price=Decimal("35.00"))
    adjust_stock(product=prod, quantity_delta=5, reason=StockMovement.Reason.RESTOCK)

    buyer = User.objects.create_user(email="ppfail@example.com", password="StrongPassword123!")
    addr = _create_address(buyer)
    add_item_to_cart(user=buyer, product=prod, quantity=2)

    client = APIClient()
    client.force_authenticate(user=buyer)

    with patch("apps.orders.services.create_paypal_order", side_effect=PayPalAPIError("Gateway timeout")):
        res = client.post(
            reverse("paypal-order-create"),
            {
                "address_id": addr.id,
                "payment_method": "paypal_express",
                "idempotency_key": "pp-fail-1",
            },
            format="json",
        )

    assert res.status_code == 502
    assert InventoryRecord.objects.get(product=prod).quantity_on_hand == 5
    order = Order.objects.get(user=buyer, idempotency_key="pp-fail-1")
    assert order.status == Order.Status.CANCELLED
    assert order.payment_status == Order.PaymentStatus.FAILED


@pytest.mark.django_db
def test_checkout_requires_idempotency_key():
    cat = Category.objects.create(name="ReqKey", slug="req-key")
    prod = Product.objects.create(category=cat, sku="RK-1", name="Desk Lamp", price=Decimal("30.00"))
    adjust_stock(product=prod, quantity_delta=3, reason=StockMovement.Reason.RESTOCK)
    buyer = User.objects.create_user(email="reqkey@example.com", password="StrongPassword123!")
    addr = _create_address(buyer)
    add_item_to_cart(user=buyer, product=prod, quantity=1)

    client = APIClient()
    client.force_authenticate(user=buyer)
    res = client.post(
        reverse("customer-order-list"),
        {"address_id": addr.id, "payment_method": "cod"},
        format="json",
    )
    assert res.status_code == 400
    assert "Idempotency" in res.json()["detail"]


@pytest.mark.django_db(transaction=True)
def test_concurrent_identical_idempotency_key_creates_single_order():
    cat = Category.objects.create(name="IdemRace", slug="idem-race")
    prod = Product.objects.create(category=cat, sku="IR-1", name="Webcam", price=Decimal("75.00"))
    adjust_stock(product=prod, quantity_delta=5, reason=StockMovement.Reason.RESTOCK)

    buyer = User.objects.create_user(email="idemrace@example.com", password="StrongPassword123!")
    addr = _create_address(buyer)
    add_item_to_cart(user=buyer, product=prod, quantity=2)

    def attempt():
        close_old_connections()
        try:
            order, created = place_order(
                user=buyer, address_id=addr.id, idempotency_key="same-race-key"
            )
            return order.id, created
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(attempt)
        f2 = pool.submit(attempt)
        res1 = f1.result()
        res2 = f2.result()

    assert res1[0] == res2[0]
    assert sorted([res1[1], res2[1]]) == [False, True]
    assert Order.objects.filter(user=buyer, idempotency_key="same-race-key").count() == 1
    assert InventoryRecord.objects.get(product=prod).quantity_on_hand == 3


@pytest.mark.django_db
def test_paypal_capture_rejects_amount_currency_mismatch_and_cancelled_order(settings):
    settings.PAYPAL_CLIENT_ID = "sb-client-id"
    settings.PAYPAL_CLIENT_SECRET = "sb-client-secret"
    settings.PAYPAL_CURRENCY = "USD"
    settings.PAYPAL_MERCHANT_ID = "MERCH-123"

    cat = Category.objects.create(name="PPVerify", slug="pp-verify")
    prod = Product.objects.create(category=cat, sku="PPV-1", name="Speaker", price=Decimal("100.00"))
    adjust_stock(product=prod, quantity_delta=4, reason=StockMovement.Reason.RESTOCK)
    buyer = User.objects.create_user(email="ppverify@example.com", password="StrongPassword123!")
    addr = _create_address(buyer)
    add_item_to_cart(user=buyer, product=prod, quantity=1)

    client = APIClient()
    client.force_authenticate(user=buyer)
    with patch("apps.orders.services.create_paypal_order") as mock_create:
        mock_create.return_value = {
            "paypal_order_id": "PP-VERIFY-1",
            "status": "CREATED",
            "approve_url": "",
        }
        create_res = client.post(
            reverse("paypal-order-create"),
            {
                "address_id": addr.id,
                "payment_method": "paypal_express",
                "idempotency_key": "pp-ver-key",
            },
            format="json",
        )
    order_id = create_res.json()["order"]["id"]

    # Wrong currency rejected
    with patch("apps.orders.services.capture_paypal_order") as mock_cap:
        mock_cap.return_value = {
            "paypal_order_id": "PP-VERIFY-1",
            "status": "COMPLETED",
            "capture_id": "CAP-BAD-CUR",
            "captured_amount": "100.00",
            "currency_code": "EUR",
            "merchant_id": "MERCH-123",
        }
        bad_cur = client.post(
            reverse("paypal-order-capture"),
            {"order_id": order_id, "paypal_order_id": "PP-VERIFY-1"},
            format="json",
        )
    assert bad_cur.status_code == 502

    # Wrong amount rejected
    with patch("apps.orders.services.capture_paypal_order") as mock_cap:
        mock_cap.return_value = {
            "paypal_order_id": "PP-VERIFY-1",
            "status": "COMPLETED",
            "capture_id": "CAP-BAD-AMT",
            "captured_amount": "1.00",
            "currency_code": "USD",
            "merchant_id": "MERCH-123",
        }
        bad_amt = client.post(
            reverse("paypal-order-capture"),
            {"order_id": order_id, "paypal_order_id": "PP-VERIFY-1"},
            format="json",
        )
    assert bad_amt.status_code == 502

    # Cancel order, then capture attempt returns 409 Conflict
    assert client.post(
        reverse("paypal-order-cancel"), {"order_id": order_id}, format="json"
    ).status_code == 200
    late_cap = client.post(
        reverse("paypal-order-capture"),
        {"order_id": order_id, "paypal_order_id": "PP-VERIFY-1"},
        format="json",
    )
    assert late_cap.status_code == 409
