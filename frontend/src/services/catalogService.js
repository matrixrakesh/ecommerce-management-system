import { apiRequest } from "./apiClient";

function buildQuery(params = {}) {
  const sp = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== "") {
      sp.set(k, String(v));
    }
  });
  const qs = sp.toString();
  return qs ? `?${qs}` : "";
}

export function getCategories() {
  return apiRequest("/categories/", { skipAuth: true });
}

export function getCategoryMenu() {
  return apiRequest("/categories/menu/", { skipAuth: true });
}

export function getBrands() {
  return apiRequest("/products/brands/", { skipAuth: true });
}

export function getProducts(params = {}) {
  return apiRequest(`/products/${buildQuery(params)}`, { skipAuth: true });
}

export function getProduct(id) {
  return apiRequest(`/products/${id}/`, { skipAuth: true });
}

export function adminListCategories() {
  return apiRequest("/admin/categories/");
}

export function adminCreateCategory(payload) {
  return apiRequest("/admin/categories/", { method: "POST", body: payload });
}

export function adminUpdateCategory(id, payload) {
  return apiRequest(`/admin/categories/${id}/`, { method: "PATCH", body: payload });
}

export function adminListProducts(params = {}) {
  return apiRequest(`/admin/products/${buildQuery(params)}`);
}

export function adminCreateProduct(payload) {
  return apiRequest("/admin/products/", { method: "POST", body: payload });
}

export function adminUpdateProduct(id, payload) {
  return apiRequest(`/admin/products/${id}/`, { method: "PATCH", body: payload });
}

export function adminUploadProductImage(productId, formData) {
  return apiRequest(`/admin/products/${productId}/images/`, {
    method: "POST",
    body: formData,
  });
}
