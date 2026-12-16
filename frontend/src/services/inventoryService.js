import { apiRequest } from "./apiClient";

export function getInventory(params = {}) {
  const sp = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== "") {
      sp.set(k, String(v));
    }
  });
  const qs = sp.toString() ? `?${sp.toString()}` : "";
  return apiRequest(`/admin/inventory/${qs}`);
}

export function adjustInventory(productId, payload) {
  return apiRequest(`/admin/inventory/${productId}/adjust/`, {
    method: "POST",
    body: payload,
  });
}

export function getStockMovements(productId) {
  return apiRequest(`/admin/inventory/${productId}/movements/`);
}
