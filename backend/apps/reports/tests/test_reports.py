from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient

from apps.cart.services import add_item_to_cart
from apps.catalog.models import Category, Product
from apps.customers.models import Address
from apps.inventory.models import StockMovement
from apps.inventory.services import adjust_stock
from apps.orders.models import Order
from apps.orders.services import place_order, transition_order_status

User = get_user_model()


@pytest.mark.django_db
def test_admin_reports_summaries_and_permissions():
    cat = Category.objects.create(name="Electronics", slug="electronics")
    p1 = Product.objects.create(category=cat, sku="RPT-1", name="Dock", price=Decimal("50.00"))
    p2 = Product.objects.create(category=cat, sku="RPT-2", name="Stand", price=Decimal("25.00"))
    adjust_stock(product=p1, quantity_delta=10, reason=StockMovement.Reason.RESTOCK)
    adjust_stock(product=p2, quantity_delta=2, reason=StockMovement.Reason.RESTOCK)

    buyer = User.objects.create_user(email="buyer@example.com", password="StrongPassword123!")
    staff = User.objects.create_user(
        email="staff@example.com", password="StrongPassword123!", is_staff=True
    )
    addr = Address.objects.create(
        user=buyer,
        recipient_name="Buyer",
        line1="101 Oak St",
        city="Austin",
        postal_code="78701",
        country="USA",
    )

    add_item_to_cart(user=buyer, product=p1, quantity=2)
    order1, _ = place_order(user=buyer, address_id=addr.id, idempotency_key="rpt-1")

    add_item_to_cart(user=buyer, product=p2, quantity=1)
    order2, _ = place_order(user=buyer, address_id=addr.id, idempotency_key="rpt-2")
    transition_order_status(order=order2, new_status=Order.Status.CANCELLED, actor=staff)

    client = APIClient()
    client.force_authenticate(user=buyer)
    assert client.get(reverse("admin-report-sales")).status_code == 403

    client.force_authenticate(user=staff)
    sales_res = client.get(reverse("admin-report-sales"))
    assert sales_res.status_code == 200
    assert sales_res.json()["total_orders"] == 1
    assert sales_res.json()["cancelled_orders"] == 1
    assert sales_res.json()["total_revenue"] == "100.00"

    orders_res = client.get(reverse("admin-report-orders"))
    assert orders_res.status_code == 200
    by_status = {row["status"]: row for row in orders_res.json()}
    assert by_status["pending"]["order_count"] == 1
    assert by_status["cancelled"]["order_count"] == 1

    inv_res = client.get(reverse("admin-report-inventory"), {"low_stock_threshold": 5})
    assert inv_res.status_code == 200
    assert inv_res.json()["total_skus"] == 2
    assert inv_res.json()["low_stock_count"] == 1
    assert inv_res.json()["low_stock_items"][0]["sku"] == "RPT-2"
    assert inv_res.json()["total_units_on_hand"] == 10
    assert inv_res.json()["total_inventory_value"] == "450.00"
