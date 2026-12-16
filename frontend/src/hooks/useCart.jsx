import { createContext, useCallback, useContext, useEffect, useState } from "react";
import * as cartService from "../services/cartService";
import { useAuth } from "./useAuth";

const CartContext = createContext(null);

export function CartProvider({ children }) {
  const { user } = useAuth();
  const [cart, setCart] = useState(null);
  const [loading, setLoading] = useState(false);
  const [cartError, setCartError] = useState(null);

  const refreshCart = useCallback(async () => {
    if (!user) {
      setCart(null);
      setCartError(null);
      return null;
    }
    setLoading(true);
    setCartError(null);
    try {
      const data = await cartService.getCart();
      setCart(data);
      return data;
    } catch (err) {
      setCartError(err);
      return null;
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    refreshCart();
  }, [refreshCart]);

  const addItem = useCallback(async (productId, quantity = 1) => {
    setCartError(null);
    const updated = await cartService.addToCart(productId, quantity);
    setCart(updated);
    return updated;
  }, []);

  const updateItem = useCallback(async (itemId, quantity) => {
    setCartError(null);
    const updated = await cartService.updateCartItem(itemId, quantity);
    setCart(updated);
    return updated;
  }, []);

  const removeItem = useCallback(async (itemId) => {
    setCartError(null);
    await cartService.removeCartItem(itemId);
    return refreshCart();
  }, [refreshCart]);

  return (
    <CartContext.Provider
      value={{ cart, loading, cartError, refreshCart, addItem, updateItem, removeItem, setCart }}
    >
      {children}
    </CartContext.Provider>
  );
}

export function useCart() {
  const ctx = useContext(CartContext);
  if (!ctx) {
    throw new Error("useCart must be used inside CartProvider");
  }
  return ctx;
}
