import { useEffect, useRef, useState } from "react";
import { cancelPayPalOrder, capturePayPalOrder, createPayPalOrder } from "../services/orderService";

function loadPayPalSdk(clientId, currency = "USD") {
  return new Promise((resolve, reject) => {
    if (window.paypal?.Buttons) {
      resolve(window.paypal);
      return;
    }
    const existing = document.querySelector('script[data-paypal-sdk="true"]');
    if (existing) {
      existing.addEventListener("load", () => resolve(window.paypal));
      existing.addEventListener("error", () => reject(new Error("Failed to load PayPal SDK.")));
      return;
    }
    const script = document.createElement("script");
    script.src = `https://www.paypal.com/sdk/js?client-id=${encodeURIComponent(
      clientId
    )}&currency=${encodeURIComponent(currency)}&intent=capture`;
    script.async = true;
    script.dataset.paypalSdk = "true";
    script.onload = () => {
      if (window.paypal?.Buttons) {
        resolve(window.paypal);
      } else {
        reject(new Error("PayPal SDK loaded without Buttons API."));
      }
    };
    script.onerror = () => reject(new Error("Failed to load PayPal JS SDK from paypal.com."));
    document.body.appendChild(script);
  });
}

export function PayPalExpressButtons({
  clientId,
  currency = "USD",
  addressId,
  idempotencyKey,
  disabled,
  onSuccess,
  onError,
}) {
  const containerRef = useRef(null);
  const localOrderIdRef = useRef(null);
  const [sdkReady, setSdkReady] = useState(false);

  useEffect(() => {
    let cancelled = false;
    if (!clientId || disabled) return;

    loadPayPalSdk(clientId, currency)
      .then((paypal) => {
        if (cancelled || !containerRef.current) return;
        containerRef.current.innerHTML = "";
        setSdkReady(true);

        paypal
          .Buttons({
            style: { layout: "vertical", color: "gold", shape: "rect", label: "checkout" },
            createOrder: async () => {
              onError(null);
              const res = await createPayPalOrder(
                Number(addressId),
                idempotencyKey,
                "paypal_express"
              );
              localOrderIdRef.current = res.order.id;
              return res.paypal_order_id;
            },
            onApprove: async (data) => {
              const captured = await capturePayPalOrder(localOrderIdRef.current, data.orderID);
              onSuccess(captured);
            },
            onCancel: async () => {
              if (localOrderIdRef.current) {
                await cancelPayPalOrder(localOrderIdRef.current).catch(() => {});
                localOrderIdRef.current = null;
              }
              onError("PayPal Express Checkout was cancelled.");
            },
            onError: async (err) => {
              if (localOrderIdRef.current) {
                await cancelPayPalOrder(localOrderIdRef.current).catch(() => {});
                localOrderIdRef.current = null;
              }
              onError(err?.message || "PayPal Express Checkout encountered an error.");
            },
          })
          .render(containerRef.current);
      })
      .catch((err) => {
        if (!cancelled) onError(err.message);
      });

    return () => {
      cancelled = true;
    };
  }, [clientId, currency, addressId, idempotencyKey, disabled, onSuccess, onError]);

  if (disabled) {
    return (
      <p style={{ color: "var(--muted)", fontSize: "0.9rem" }}>
        Select a delivery address to load PayPal Express Checkout.
      </p>
    );
  }

  return (
    <div>
      {!sdkReady && (
        <p style={{ color: "var(--muted)", fontSize: "0.9rem" }}>Loading PayPal Express button...</p>
      )}
      <div ref={containerRef} />
    </div>
  );
}
