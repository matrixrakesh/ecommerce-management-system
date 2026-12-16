import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient

from apps.customers.models import CustomerProfile

User = get_user_model()


@pytest.mark.django_db
def test_create_user_normalizes_email():
    user = User.objects.create_user(email="Alice@Example.COM", password="StrongPassword123!")
    assert user.email == "alice@example.com"
    assert user.is_staff is False
    assert user.check_password("StrongPassword123!")


@pytest.mark.django_db
def test_register_creates_user_and_profile():
    client = APIClient()
    response = client.post(
        reverse("auth-register"),
        {
            "email": "Shopper@Example.com",
            "password": "StrongPassword123!",
            "full_name": "Test Shopper",
            "phone": "+1-555-0100",
        },
        format="json",
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "shopper@example.com"
    assert "password" not in data

    user = User.objects.get(email="shopper@example.com")
    profile = CustomerProfile.objects.get(user=user)
    assert profile.full_name == "Test Shopper"
    assert profile.phone == "+1-555-0100"


@pytest.mark.django_db
def test_register_rejects_duplicate_email():
    User.objects.create_user(email="dup@example.com", password="StrongPassword123!")
    client = APIClient()
    response = client.post(
        reverse("auth-register"),
        {"email": "DUP@example.com", "password": "StrongPassword123!"},
        format="json",
    )
    assert response.status_code == 400
    assert "email" in response.json()


@pytest.mark.django_db
def test_token_obtain_refresh_me_and_logout_flow():
    User.objects.create_user(
        email="buyer@example.com",
        password="StrongPassword123!",
        full_name="Buyer One",
    )
    client = APIClient()

    login_res = client.post(
        reverse("auth-token"),
        {"email": "buyer@example.com", "password": "StrongPassword123!"},
        format="json",
    )
    assert login_res.status_code == 200
    body = login_res.json()
    assert "access" in body
    assert "refresh" not in body
    assert body["user"]["email"] == "buyer@example.com"
    assert settings.JWT_REFRESH_COOKIE_NAME in login_res.cookies
    refresh_cookie = login_res.cookies[settings.JWT_REFRESH_COOKIE_NAME]
    assert refresh_cookie["httponly"] is True

    # Access /auth/me/ with Bearer token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {body['access']}")
    me_res = client.get(reverse("auth-me"))
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "buyer@example.com"

    # Refresh token rotates cookie and returns new access token
    client.credentials()
    client.cookies[settings.JWT_REFRESH_COOKIE_NAME] = refresh_cookie.value
    refresh_res = client.post(reverse("auth-token-refresh"))
    assert refresh_res.status_code == 200
    new_access = refresh_res.json()["access"]
    assert new_access
    rotated_refresh = refresh_res.cookies[settings.JWT_REFRESH_COOKIE_NAME].value

    # Reusing the old blacklisted refresh token fails with 401
    client.cookies[settings.JWT_REFRESH_COOKIE_NAME] = refresh_cookie.value
    replay_res = client.post(reverse("auth-token-refresh"))
    assert replay_res.status_code == 401

    # Logout blacklists the active refresh token
    client.cookies[settings.JWT_REFRESH_COOKIE_NAME] = rotated_refresh
    logout_res = client.post(reverse("auth-logout"))
    assert logout_res.status_code == 204

    client.cookies[settings.JWT_REFRESH_COOKIE_NAME] = rotated_refresh
    after_logout_res = client.post(reverse("auth-token-refresh"))
    assert after_logout_res.status_code == 401


@pytest.mark.django_db
def test_me_requires_authentication():
    client = APIClient()
    response = client.get(reverse("auth-me"))
    assert response.status_code == 401


@pytest.mark.django_db
def test_refresh_rejects_missing_or_invalid_cookie_and_clears_cookie():
    client = APIClient()
    missing_res = client.post(reverse("auth-token-refresh"))
    assert missing_res.status_code == 401

    client.cookies[settings.JWT_REFRESH_COOKIE_NAME] = "not-a-valid-jwt-token"
    invalid_res = client.post(reverse("auth-token-refresh"))
    assert invalid_res.status_code == 401
    assert invalid_res.cookies[settings.JWT_REFRESH_COOKIE_NAME].value == ""
