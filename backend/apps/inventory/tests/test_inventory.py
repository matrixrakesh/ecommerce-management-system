from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, close_old_connections, transaction
from django.urls import reverse
from rest_framework.test import APIClient

from apps.catalog.models import Category, Product
from apps.inventory.models import InventoryRecord, StockMovement
from apps.inventory.services import InvalidStockAdjustmentError, adjust_stock

User = get_user_model()


@pytest.mark.django_db
def test_product_creation_initializes_inventory_and_enforces_non_negative_constraint():
    cat = Category.objects.create(name="Storage", slug="storage")
    product = Product.objects.create(
        category=cat, sku="SSD-1TB", name="1TB NVMe SSD", price=Decimal("79.99")
    )
    record = InventoryRecord.objects.get(product=product)
    assert record.quantity_on_hand == 0

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            InventoryRecord.objects.filter(pk=record.pk).update(quantity_on_hand=-5)


@pytest.mark.django_db
def test_adjust_stock_service_creates_movement_and_rejects_negative_balance():
    cat = Category.objects.create(name="Memory", slug="memory")
    product = Product.objects.create(
        category=cat, sku="RAM-32", name="32GB DDR5", price=Decimal("110.00")
    )
    staff = User.objects.create_user(
        email="invstaff@example.com", password="StrongPassword123!", is_staff=True
    )

    updated = adjust_stock(
        product=product,
        quantity_delta=15,
        reason=StockMovement.Reason.RESTOCK,
        actor=staff,
        reference="PO-1001",
    )
    assert updated.quantity_on_hand == 15
    movement = StockMovement.objects.get(inventory=updated)
    assert movement.quantity_delta == 15
    assert movement.reference == "PO-1001"
    assert movement.created_by == staff

    with pytest.raises(InvalidStockAdjustmentError):
        adjust_stock(
            product=product,
            quantity_delta=-20,
            reason=StockMovement.Reason.ADJUSTMENT,
            actor=staff,
        )

    updated.refresh_from_db()
    assert updated.quantity_on_hand == 15


@pytest.mark.django_db
def test_admin_inventory_endpoints_and_permissions():
    cat = Category.objects.create(name="Cables", slug="cables")
    product = Product.objects.create(
        category=cat, sku="USB-C-2M", name="USB-C Cable 2m", price=Decimal("14.50")
    )
    customer = User.objects.create_user(email="cust@example.com", password="StrongPassword123!")
    staff = User.objects.create_user(
        email="staff@example.com", password="StrongPassword123!", is_staff=True
    )

    client = APIClient()
    assert client.get(reverse("admin-inventory-list")).status_code == 401

    client.force_authenticate(user=customer)
    assert client.get(reverse("admin-inventory-list")).status_code == 403

    client.force_authenticate(user=staff)
    adj_res = client.post(
        reverse("admin-inventory-adjust", kwargs={"product_id": product.id}),
        {"quantity_delta": 25, "reason": "restock", "reference": "INIT-01"},
        format="json",
    )
    assert adj_res.status_code == 200
    assert adj_res.json()["quantity_on_hand"] == 25

    bad_adj = client.post(
        reverse("admin-inventory-adjust", kwargs={"product_id": product.id}),
        {"quantity_delta": -30, "reason": "adjustment"},
        format="json",
    )
    assert bad_adj.status_code == 400

    mov_res = client.get(reverse("admin-inventory-movements", kwargs={"product_id": product.id}))
    assert mov_res.status_code == 200
    assert mov_res.json()["count"] == 1
    assert mov_res.json()["results"][0]["quantity_delta"] == 25

    # Public product detail exposes availability boolean, not exact internal stock count
    client.force_authenticate(user=None)
    pub_res = client.get(reverse("public-product-detail", kwargs={"pk": product.id}))
    assert pub_res.status_code == 200
    assert pub_res.json()["in_stock"] is True
    assert "quantity_on_hand" not in pub_res.json()


@pytest.mark.django_db(transaction=True)
def test_concurrent_stock_adjustments_preserve_exact_balance():
    cat = Category.objects.create(name="RaceInv", slug="race-inv")
    prod = Product.objects.create(
        category=cat, sku="INV-RACE-1", name="SSD Drive", price=Decimal("89.00")
    )

    def bump():
        close_old_connections()
        try:
            adjust_stock(product=prod, quantity_delta=3, reason=StockMovement.Reason.RESTOCK)
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(bump) for _ in range(4)]
        for f in futures:
            f.result()

    assert InventoryRecord.objects.get(product=prod).quantity_on_hand == 12
    assert StockMovement.objects.filter(inventory__product=prod).count() == 4
