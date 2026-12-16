import { apiRequest } from "./apiClient";

export function getCart() {
  return apiRequest("/cart/");
}

export function addToCart(productId, quantity = 1) {
  return apiRequest("/cart/items/", {
    method: "POST",
    body: { product_id: productId, quantity },
  });
}

export function updateCartItem(itemId, quantity) {
  return apiRequest(`/cart/items/${itemId}/`, {
    method: "PATCH",
    body: { quantity },
  });
}

export function removeCartItem(itemId) {
  return apiRequest(`/cart/items/${itemId}/`, { method: "DELETE" });
}
