import { apiRequest } from "./apiClient";

export function getSalesReport(params = {}) {
  const sp = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v) sp.set(k, v);
  });
  const qs = sp.toString() ? `?${sp.toString()}` : "";
  return apiRequest(`/admin/reports/sales/${qs}`);
}

export function getOrdersReport() {
  return apiRequest("/admin/reports/orders/");
}

export function getInventoryReport(threshold = 5) {
  return apiRequest(`/admin/reports/inventory/?low_stock_threshold=${threshold}`);
}
