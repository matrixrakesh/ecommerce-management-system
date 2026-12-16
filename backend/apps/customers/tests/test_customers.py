import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient

from apps.customers.models import Address

User = get_user_model()


@pytest.mark.django_db
def test_customer_profile_read_and_update():
    user = User.objects.create_user(
        email="c1@example.com", password="StrongPassword123!", full_name="Initial Name"
    )
    client = APIClient()
    client.force_authenticate(user=user)

    res_get = client.get(reverse("my-profile"))
    assert res_get.status_code == 200
    assert res_get.json()["email"] == "c1@example.com"
    assert res_get.json()["full_name"] == "Initial Name"

    res_patch = client.patch(
        reverse("my-profile"),
        {"full_name": "Updated Name", "phone": "+1-555-0199"},
        format="json",
    )
    assert res_patch.status_code == 200
    assert res_patch.json()["full_name"] == "Updated Name"
    assert res_patch.json()["phone"] == "+1-555-0199"
    user.refresh_from_db()
    assert user.full_name == "Updated Name"


@pytest.mark.django_db
def test_customer_address_ownership_and_default_switch():
    user1 = User.objects.create_user(email="u1@example.com", password="StrongPassword123!")
    user2 = User.objects.create_user(email="u2@example.com", password="StrongPassword123!")

    client1 = APIClient()
    client1.force_authenticate(user=user1)

    addr1_res = client1.post(
        reverse("my-address-list"),
        {
            "label": "Home",
            "recipient_name": "User One",
            "line1": "100 Main St",
            "city": "Austin",
            "state": "TX",
            "postal_code": "78701",
            "country": "USA",
            "is_default": True,
        },
        format="json",
    )
    assert addr1_res.status_code == 201
    addr1_id = addr1_res.json()["id"]

    addr2_res = client1.post(
        reverse("my-address-list"),
        {
            "label": "Office",
            "recipient_name": "User One",
            "line1": "200 Congress Ave",
            "city": "Austin",
            "state": "TX",
            "postal_code": "78701",
            "country": "USA",
            "is_default": True,
        },
        format="json",
    )
    assert addr2_res.status_code == 201
    assert Address.objects.get(pk=addr1_id).is_default is False
    assert Address.objects.get(pk=addr2_res.json()["id"]).is_default is True

    # User 2 cannot read, update, or delete User 1's address (returns 404)
    client2 = APIClient()
    client2.force_authenticate(user=user2)
    assert client2.get(reverse("my-address-list")).json() == []
    detail_url = reverse("my-address-detail", kwargs={"pk": addr1_id})
    assert client2.get(detail_url).status_code == 404
    assert client2.patch(detail_url, {"city": "Dallas"}, format="json").status_code == 404
    assert client2.delete(detail_url).status_code == 404


@pytest.mark.django_db
def test_admin_customers_endpoint_requires_staff():
    customer = User.objects.create_user(email="cust@example.com", password="StrongPassword123!")
    staff = User.objects.create_user(
        email="staff@example.com", password="StrongPassword123!", is_staff=True
    )

    client = APIClient()
    assert client.get(reverse("admin-customer-list")).status_code == 401

    client.force_authenticate(user=customer)
    assert client.get(reverse("admin-customer-list")).status_code == 403

    client.force_authenticate(user=staff)
    res = client.get(reverse("admin-customer-list"))
    assert res.status_code == 200
    emails = [row["email"] for row in res.json()["results"]]
    assert "cust@example.com" in emails
    assert "staff@example.com" not in emails
