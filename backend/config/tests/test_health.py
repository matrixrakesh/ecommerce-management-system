from django.core.exceptions import ImproperlyConfigured
import pytest
from django.urls import reverse

from config.settings.base import DEV_INSECURE_SECRET_KEY, validate_production_settings


@pytest.mark.django_db
def test_health_check_returns_ok(client):
    response = client.get(reverse("health-check"))
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_production_settings_reject_placeholder_secrets_and_db_passwords():
    valid_db = {
        "ENGINE": "django.db.backends.mysql",
        "NAME": "ecommerce_db",
        "USER": "app_user",
        "PASSWORD": "strong-unique-prod-password",
        "HOST": "db.internal",
    }
    with pytest.raises(ImproperlyConfigured):
        validate_production_settings(DEV_INSECURE_SECRET_KEY, valid_db)

    with pytest.raises(ImproperlyConfigured):
        validate_production_settings("", valid_db)

    with pytest.raises(ImproperlyConfigured):
        validate_production_settings(
            "super-strong-prod-secret-987654321",
            {**valid_db, "PASSWORD": "replace-with-a-local-password"},
        )

    # Valid production values succeed without raising
    validate_production_settings("super-strong-prod-secret-987654321", valid_db)
