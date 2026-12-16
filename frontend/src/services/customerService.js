import { apiRequest } from "./apiClient";

export function getProfile() {
  return apiRequest("/customers/me/");
}

export function updateProfile(payload) {
  return apiRequest("/customers/me/", { method: "PATCH", body: payload });
}

export function getAddresses() {
  return apiRequest("/customers/me/addresses/");
}

export function createAddress(payload) {
  return apiRequest("/customers/me/addresses/", { method: "POST", body: payload });
}

export function updateAddress(id, payload) {
  return apiRequest(`/customers/me/addresses/${id}/`, { method: "PATCH", body: payload });
}

export function deleteAddress(id) {
  return apiRequest(`/customers/me/addresses/${id}/`, { method: "DELETE" });
}
