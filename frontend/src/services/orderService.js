import { apiRequest } from "./apiClient";

export function placeOrder(addressId, idempotencyKey, paymentMethod = "cod") {
  return apiRequest("/orders/", {
    method: "POST",
    body: {
      address_id: addressId,
      payment_method: paymentMethod,
      idempotency_key: idempotencyKey,
    },
    headers: { "Idempotency-Key": idempotencyKey },
  });
}

export function getPayPalConfig() {
  return apiRequest("/orders/paypal/config/", { skipAuth: true });
}

export function createPayPalOrder(addressId, idempotencyKey, paymentMethod) {
  return apiRequest("/orders/paypal/create/", {
    method: "POST",
    body: {
      address_id: addressId,
      payment_method: paymentMethod,
      idempotency_key: idempotencyKey,
    },
    headers: { "Idempotency-Key": idempotencyKey },
  });
}

export function capturePayPalOrder(orderId, paypalOrderId) {
  return apiRequest("/orders/paypal/capture/", {
    method: "POST",
    body: { order_id: orderId, paypal_order_id: paypalOrderId },
  });
}

export function cancelPayPalOrder(orderId) {
  return apiRequest("/orders/paypal/cancel/", {
    method: "POST",
    body: { order_id: orderId },
  });
}

export function getOrders(page = 1) {
  return apiRequest(`/orders/?page=${page}`);
}

export function getOrder(id) {
  return apiRequest(`/orders/${id}/`);
}

export function adminListOrders(params = {}) {
  const sp = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== "") {
      sp.set(k, String(v));
    }
  });
  const qs = sp.toString() ? `?${sp.toString()}` : "";
  return apiRequest(`/admin/orders/${qs}`);
}

export function adminUpdateOrderStatus(orderId, status, note = "") {
  return apiRequest(`/admin/orders/${orderId}/status/`, {
    method: "PATCH",
    body: { status, note },
  });
}
