from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.db import close_old_connections
from django.urls import reverse
from rest_framework.test import APIClient

from apps.cart.models import CartItem
from apps.cart.services import add_item_to_cart
from apps.catalog.models import Category, Product
from apps.inventory.models import StockMovement
from apps.inventory.services import adjust_stock

User = get_user_model()


@pytest.mark.django_db
def test_cart_add_update_remove_and_backend_total_calculation():
    cat = Category.objects.create(name="Peripherals", slug="peripherals")
    product = Product.objects.create(
        category=cat, sku="MS-100", name="Wireless Mouse", price=Decimal("29.50")
    )
    adjust_stock(product=product, quantity_delta=5, reason=StockMovement.Reason.RESTOCK)

    buyer = User.objects.create_user(email="buyer@example.com", password="StrongPassword123!")
    other = User.objects.create_user(email="other@example.com", password="StrongPassword123!")

    client = APIClient()
    client.force_authenticate(user=buyer)

    # Add 2 units
    add_res = client.post(
        reverse("cart-item-create"),
        {"product_id": product.id, "quantity": 2},
        format="json",
    )
    assert add_res.status_code == 201
    assert add_res.json()["item_count"] == 2
    assert add_res.json()["total_amount"] == "59.00"
    item_id = add_res.json()["items"][0]["id"]

    # Adding beyond available stock returns 409
    over_res = client.post(
        reverse("cart-item-create"),
        {"product_id": product.id, "quantity": 4},
        format="json",
    )
    assert over_res.status_code == 409

    # Update quantity to 3
    patch_res = client.patch(
        reverse("cart-item-detail", kwargs={"item_id": item_id}),
        {"quantity": 3},
        format="json",
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["total_amount"] == "88.50"

    # Other customer cannot modify or delete buyer's cart item (404)
    other_client = APIClient()
    other_client.force_authenticate(user=other)
    assert (
        other_client.patch(
            reverse("cart-item-detail", kwargs={"item_id": item_id}),
            {"quantity": 1},
            format="json",
        ).status_code
        == 404
    )
    assert (
        other_client.delete(reverse("cart-item-detail", kwargs={"item_id": item_id})).status_code
        == 404
    )

    # Buyer deletes item
    del_res = client.delete(reverse("cart-item-detail", kwargs={"item_id": item_id}))
    assert del_res.status_code == 204
    assert client.get(reverse("cart-detail")).json()["item_count"] == 0


@pytest.mark.django_db(transaction=True)
def test_concurrent_cart_add_same_product_accumulates_safely():
    cat = Category.objects.create(name="ConcurrentCart", slug="concurrent-cart")
    product = Product.objects.create(
        category=cat, sku="CC-1", name="Mechanical Keypad", price=Decimal("40.00")
    )
    adjust_stock(product=product, quantity_delta=10, reason=StockMovement.Reason.RESTOCK)
    buyer = User.objects.create_user(email="cartrace@example.com", password="StrongPassword123!")

    def add_units(qty):
        close_old_connections()
        try:
            add_item_to_cart(user=buyer, product=product, quantity=qty)
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(add_units, 1)
        f2 = pool.submit(add_units, 2)
        f1.result()
        f2.result()

    items = CartItem.objects.filter(cart__user=buyer, product=product)
    assert items.count() == 1
    assert items.first().quantity == 3
