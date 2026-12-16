import base64
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings


class PayPalConfigurationError(Exception):
    """Raised when PayPal API credentials are missing."""


class PayPalAPIError(Exception):
    """Raised when PayPal REST API returns an error or cannot be reached."""


def get_paypal_base_url() -> str:
    if getattr(settings, "PAYPAL_MODE", "sandbox") == "live":
        return "https://api-m.paypal.com"
    return "https://api-m.sandbox.paypal.com"


def get_paypal_currency() -> str:
    return getattr(settings, "PAYPAL_CURRENCY", "USD").strip().upper() or "USD"


def is_paypal_configured() -> bool:
    return bool(
        getattr(settings, "PAYPAL_CLIENT_ID", "").strip()
        and getattr(settings, "PAYPAL_CLIENT_SECRET", "").strip()
    )


def _require_paypal_credentials() -> tuple[str, str]:
    client_id = getattr(settings, "PAYPAL_CLIENT_ID", "").strip()
    client_secret = getattr(settings, "PAYPAL_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        raise PayPalConfigurationError(
            "PayPal is not configured. Set PAYPAL_CLIENT_ID and PAYPAL_CLIENT_SECRET in .env."
        )
    return client_id, client_secret


def _http_json(req: Request) -> dict:
    try:
        with urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise PayPalAPIError(f"PayPal API error ({exc.code}): {body}") from exc
    except URLError as exc:
        raise PayPalAPIError(f"Unable to reach PayPal API: {exc.reason}") from exc


def get_paypal_access_token() -> str:
    """Obtain an OAuth2 access token from PayPal."""
    client_id, client_secret = _require_paypal_credentials()
    creds = base64.b64encode(f"{client_id}:{client_secret}".encode("utf-8")).decode("ascii")
    payload = urlencode({"grant_type": "client_credentials"}).encode("utf-8")
    req = Request(
        url=f"{get_paypal_base_url()}/v1/oauth2/token",
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Basic {creds}",
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
        },
    )
    data = _http_json(req)
    token = data.get("access_token")
    if not token:
        raise PayPalAPIError("PayPal OAuth response did not include an access_token.")
    return token


def create_paypal_order(*, order, return_url: str = "", cancel_url: str = "") -> dict:
    """Create a PayPal Orders v2 order for Standard redirect or Express SDK popup."""
    access_token = get_paypal_access_token()
    body: dict = {
        "intent": "CAPTURE",
        "purchase_units": [
            {
                "reference_id": order.order_number,
                "custom_id": str(order.id),
                "description": f"Order {order.order_number}",
                "amount": {
                    "currency_code": get_paypal_currency(),
                    "value": f"{order.total_amount:.2f}",
                },
            }
        ],
    }

    if return_url and cancel_url:
        body["payment_source"] = {
            "paypal": {
                "experience_context": {
                    "payment_method_preference": "IMMEDIATE_PAYMENT_REQUIRED",
                    "user_action": "PAY_NOW",
                    "return_url": return_url,
                    "cancel_url": cancel_url,
                }
            }
        }

    req = Request(
        url=f"{get_paypal_base_url()}/v2/checkout/orders",
        data=json.dumps(body).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
            "PayPal-Request-Id": f"{order.order_number}-create",
        },
    )
    data = _http_json(req)
    approve_url = ""
    for link in data.get("links", []):
        if link.get("rel") in ("payer-action", "approve"):
            approve_url = link.get("href", "")
            break
    return {
        "paypal_order_id": data.get("id", ""),
        "status": data.get("status", ""),
        "approve_url": approve_url,
    }


def capture_paypal_order(paypal_order_id: str) -> dict:
    """Capture an approved PayPal Orders v2 order."""
    access_token = get_paypal_access_token()
    req = Request(
        url=f"{get_paypal_base_url()}/v2/checkout/orders/{paypal_order_id}/capture",
        data=b"{}",
        method="POST",
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
            "PayPal-Request-Id": f"{paypal_order_id}-capture",
        },
    )
    data = _http_json(req)
    capture_id = ""
    captured_amount = ""
    currency_code = ""
    merchant_id = ""
    custom_id = ""
    reference_id = ""
    for unit in data.get("purchase_units", []):
        custom_id = unit.get("custom_id", "") or custom_id
        reference_id = unit.get("reference_id", "") or reference_id
        payee = unit.get("payee") or {}
        if payee.get("merchant_id"):
            merchant_id = payee.get("merchant_id", "")
        captures = unit.get("payments", {}).get("captures", [])
        if captures:
            cap = captures[0]
            capture_id = cap.get("id", "")
            cap_amount = cap.get("amount") or {}
            captured_amount = cap_amount.get("value", "")
            currency_code = cap_amount.get("currency_code", "")
            break
    return {
        "paypal_order_id": data.get("id", paypal_order_id),
        "status": data.get("status", ""),
        "capture_id": capture_id,
        "captured_amount": captured_amount,
        "currency_code": currency_code,
        "merchant_id": merchant_id,
        "custom_id": custom_id,
        "reference_id": reference_id,
    }
