from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient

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
