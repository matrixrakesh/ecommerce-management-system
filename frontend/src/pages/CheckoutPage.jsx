import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { PayPalExpressButtons } from "../components/PayPalExpressButtons";
import { EmptyState, ErrorBanner, LoadingState } from "../components/StateViews";
import { useCart } from "../hooks/useCart";
import { createAddress, getAddresses } from "../services/customerService";
import { createPayPalOrder, getPayPalConfig, placeOrder } from "../services/orderService";

function generateKey() {
  if (typeof crypto !== "undefined" && crypto.randomUUID) {
    return crypto.randomUUID();
  }
  return `chk-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

const PAYMENT_METHODS = [
  {
    id: "cod",
    label: "Cash on Delivery (COD)",
    description: "Pay with cash when your order is delivered.",
  },
  {
    id: "paypal_standard",
    label: "PayPal Standard",
    description: "Redirects to PayPal to review and complete your payment.",
  },
  {
    id: "paypal_express",
    label: "PayPal Express Checkout",
    description: "Opens the PayPal Express Checkout popup directly on this page.",
  },
];

export function CheckoutPage() {
  const { cart, refreshCart } = useCart();
  const navigate = useNavigate();

  const [addresses, setAddresses] = useState([]);
  const [selectedAddressId, setSelectedAddressId] = useState("");
  const [paymentMethod, setPaymentMethod] = useState("cod");
  const [paypalConfig, setPaypalConfig] = useState({ configured: false, client_id: "", mode: "sandbox", currency: "USD" });
  const [idempotencyKey, setIdempotencyKey] = useState(() => generateKey());
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const [showNewAddress, setShowNewAddress] = useState(false);
  const [newAddress, setNewAddress] = useState({
    label: "Home",
    recipient_name: "",
    line1: "",
    line2: "",
    city: "",
    state: "",
    postal_code: "",
    country: "USA",
    is_default: true,
  });

  useEffect(() => {
    let active = true;
    Promise.all([
      getAddresses(),
      getPayPalConfig().catch(() => ({ configured: false, client_id: "", mode: "sandbox", currency: "USD" })),
    ])
      .then(([list, ppCfg]) => {
        if (!active) return;
        setAddresses(list);
        const def = list.find((a) => a.is_default) || list[0];
        if (def) setSelectedAddressId(String(def.id));
        if (list.length === 0) setShowNewAddress(true);
        setPaypalConfig(ppCfg);
      })
      .catch((err) => {
        if (active) setError(err);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  async function handleSaveAddress(e) {
    e.preventDefault();
    setError(null);
    try {
      const created = await createAddress(newAddress);
      setAddresses((prev) => [created, ...prev]);
      setSelectedAddressId(String(created.id));
      setShowNewAddress(false);
    } catch (err) {
      setError(err);
    }
  }

  async function handleCodCheckout() {
    if (!selectedAddressId) {
      setError("Please select or add a delivery address.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const order = await placeOrder(Number(selectedAddressId), idempotencyKey, "cod");
      await refreshCart();
      navigate(`/orders/${order.id}`, { replace: true });
    } catch (err) {
      setError(err);
    } finally {
      setSubmitting(false);
    }
  }

  async function handlePayPalStandard() {
    if (!selectedAddressId) {
      setError("Please select or add a delivery address.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const res = await createPayPalOrder(
        Number(selectedAddressId),
        idempotencyKey,
        "paypal_standard"
      );
      if (!res.approve_url) {
        throw new Error("PayPal did not return an approval redirect URL.");
      }
      window.location.assign(res.approve_url);
    } catch (err) {
      setError(err);
      setSubmitting(false);
    }
  }

  const handleExpressSuccess = useCallback(
    async (capturedOrder) => {
      await refreshCart();
      navigate(`/orders/${capturedOrder.id}`, { replace: true });
    },
    [navigate, refreshCart]
  );

  const handleExpressError = useCallback((msg) => {
    setError(msg);
    if (msg) setIdempotencyKey(generateKey());
  }, []);

  if (loading) return <LoadingState message="Preparing checkout..." />;
  if (!cart || cart.items.length === 0) {
    return (
      <EmptyState
        title="Nothing to check out"
        description="Your cart is currently empty."
        action={
          <Link to="/" className="btn">
            Return to Catalog
          </Link>
        }
      />
    );
  }

  const isPayPalSelected =
    paymentMethod === "paypal_standard" || paymentMethod === "paypal_express";

  return (
    <div style={{ display: "grid", gap: "1.25rem", gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))" }}>
      <div className="card">
        <h1 style={{ marginTop: 0 }}>Delivery Address</h1>
        <ErrorBanner error={error} />

        {addresses.length > 0 && (
          <div style={{ display: "grid", gap: "0.6rem", marginBottom: "1rem" }}>
            {addresses.map((addr) => (
              <label
                key={addr.id}
                className="card"
                style={{ display: "flex", gap: "0.75rem", alignItems: "flex-start", cursor: "pointer" }}
              >
                <input
                  type="radio"
                  name="address"
                  value={addr.id}
                  checked={String(addr.id) === selectedAddressId}
                  onChange={(e) => setSelectedAddressId(e.target.value)}
                />
                <div>
                  <strong>{addr.label || "Address"}</strong> — {addr.recipient_name}
                  <div style={{ color: "var(--muted)", fontSize: "0.9rem" }}>
                    {addr.line1} {addr.line2}, {addr.city} {addr.state} {addr.postal_code}, {addr.country}
                  </div>
                </div>
              </label>
            ))}
          </div>
        )}

        <button
          type="button"
          className="btn btn-secondary"
          onClick={() => setShowNewAddress((s) => !s)}
        >
          {showNewAddress ? "Hide address form" : "+ Add new address"}
        </button>

        {showNewAddress && (
          <form onSubmit={handleSaveAddress} style={{ marginTop: "1rem" }}>
            <div className="field">
              <label htmlFor="chk-recipient">Recipient Name</label>
              <input
                id="chk-recipient"
                required
                value={newAddress.recipient_name}
                onChange={(e) => setNewAddress({ ...newAddress, recipient_name: e.target.value })}
              />
            </div>
            <div className="field">
              <label htmlFor="chk-line1">Address Line 1</label>
              <input
                id="chk-line1"
                required
                value={newAddress.line1}
                onChange={(e) => setNewAddress({ ...newAddress, line1: e.target.value })}
              />
            </div>
            <div className="field">
              <label htmlFor="chk-city">City</label>
              <input
                id="chk-city"
                required
                value={newAddress.city}
                onChange={(e) => setNewAddress({ ...newAddress, city: e.target.value })}
              />
            </div>
            <div className="field">
              <label htmlFor="chk-postal">Postal Code</label>
              <input
                id="chk-postal"
                required
                value={newAddress.postal_code}
                onChange={(e) => setNewAddress({ ...newAddress, postal_code: e.target.value })}
              />
            </div>
            <div className="field">
              <label htmlFor="chk-country">Country</label>
              <input
                id="chk-country"
                required
                value={newAddress.country}
                onChange={(e) => setNewAddress({ ...newAddress, country: e.target.value })}
              />
            </div>
            <button type="submit" className="btn">
              Save Address
            </button>
          </form>
        )}
      </div>

      <div className="card" style={{ height: "fit-content" }}>
        <h2 style={{ marginTop: 0 }}>Payment Method</h2>
        <div style={{ display: "grid", gap: "0.6rem", marginBottom: "1.25rem" }}>
          {PAYMENT_METHODS.map((pm) => (
            <label
              key={pm.id}
              className="card"
              style={{
                display: "flex",
                gap: "0.75rem",
                alignItems: "flex-start",
                cursor: "pointer",
                padding: "0.8rem 1rem",
              }}
            >
              <input
                type="radio"
                name="payment_method"
                value={pm.id}
                checked={paymentMethod === pm.id}
                onChange={(e) => {
                  setPaymentMethod(e.target.value);
                  setError(null);
                }}
              />
              <div>
                <strong>{pm.label}</strong>
                <div style={{ color: "var(--muted)", fontSize: "0.85rem" }}>{pm.description}</div>
              </div>
            </label>
          ))}
        </div>

        <h2 style={{ marginTop: 0 }}>Order Summary</h2>
        <ul style={{ paddingLeft: "1.1rem" }}>
          {cart.items.map((item) => (
            <li key={item.id} style={{ marginBottom: "0.4rem" }}>
              {item.product_name} × {item.quantity} — <strong>${item.line_total}</strong>
            </li>
          ))}
        </ul>
        <p style={{ fontSize: "1.2rem", fontWeight: 700 }}>Total: ${cart.total_amount}</p>

        {isPayPalSelected && !paypalConfig.configured && (
          <div className="alert alert-error" role="alert">
            PayPal {paypalConfig.mode} credentials are not configured yet. Add{" "}
            <code>PAYPAL_CLIENT_ID</code> and <code>PAYPAL_CLIENT_SECRET</code> to your root{" "}
            <code>.env</code> file to enable live PayPal checkout.
          </div>
        )}

        {paymentMethod === "cod" && (
          <button
            type="button"
            className="btn"
            style={{ width: "100%" }}
            disabled={submitting || !selectedAddressId}
            onClick={handleCodCheckout}
          >
            {submitting ? "Placing Order..." : "Place Order (COD)"}
          </button>
        )}

        {paymentMethod === "paypal_standard" && (
          <button
            type="button"
            className="btn"
            style={{ width: "100%", background: "#003087", borderColor: "#003087" }}
            disabled={submitting || !selectedAddressId || !paypalConfig.configured}
            onClick={handlePayPalStandard}
          >
            {submitting ? "Redirecting to PayPal..." : "Continue to PayPal Standard"}
          </button>
        )}

        {paymentMethod === "paypal_express" && paypalConfig.configured && (
          <PayPalExpressButtons
            clientId={paypalConfig.client_id}
            currency={paypalConfig.currency}
            addressId={selectedAddressId}
            idempotencyKey={idempotencyKey}
            disabled={!selectedAddressId}
            onSuccess={handleExpressSuccess}
            onError={handleExpressError}
          />
        )}
      </div>
    </div>
  );
}
