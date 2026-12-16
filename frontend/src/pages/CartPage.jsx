import { useState } from "react";
import { Link } from "react-router-dom";
import { EmptyState, ErrorBanner, LoadingState } from "../components/StateViews";
import { useCart } from "../hooks/useCart";

export function CartPage() {
  const { cart, loading, cartError, refreshCart, updateItem, removeItem } = useCart();
  const [error, setError] = useState(null);
  const [busyItemId, setBusyItemId] = useState(null);

  async function handleQuantityChange(itemId, nextQty) {
    if (nextQty < 1) return;
    setBusyItemId(itemId);
    setError(null);
    try {
      await updateItem(itemId, nextQty);
    } catch (err) {
      setError(err);
    } finally {
      setBusyItemId(null);
    }
  }

  async function handleRemove(itemId) {
    setBusyItemId(itemId);
    setError(null);
    try {
      await removeItem(itemId);
    } catch (err) {
      setError(err);
    } finally {
      setBusyItemId(null);
    }
  }

  if (loading && !cart) return <LoadingState message="Loading cart..." />;

  const items = cart?.items || [];

  const displayError = error || cartError;

  return (
    <div>
      <h1 style={{ marginTop: 0 }}>Shopping Cart</h1>
      <ErrorBanner error={displayError} />

      {cartError && !cart ? (
        <div className="card">
          <p>Could not load your cart. Please check your connection and try again.</p>
          <button type="button" className="btn" onClick={refreshCart}>
            Retry
          </button>
        </div>
      ) : items.length === 0 ? (
        <EmptyState
          title="Your cart is empty"
          description="Browse the catalog to add products before checking out."
          action={
            <Link to="/" className="btn">
              Browse Catalog
            </Link>
          }
        />
      ) : (
        <div className="card">
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Product</th>
                  <th>Unit Price</th>
                  <th>Quantity</th>
                  <th>Line Total</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <Link to={`/products/${item.product_id}`}>{item.product_name}</Link>
                      <div style={{ fontSize: "0.85rem", color: "var(--muted)" }}>{item.sku}</div>
                    </td>
                    <td>${item.unit_price}</td>
                    <td>
                      <div style={{ display: "flex", alignItems: "center", gap: "0.4rem" }}>
                        <button
                          type="button"
                          className="btn btn-secondary"
                          disabled={busyItemId === item.id || item.quantity <= 1}
                          onClick={() => handleQuantityChange(item.id, item.quantity - 1)}
                        >
                          -
                        </button>
                        <span style={{ minWidth: "24px", textAlign: "center" }}>{item.quantity}</span>
                        <button
                          type="button"
                          className="btn btn-secondary"
                          disabled={busyItemId === item.id || item.quantity >= item.available_stock}
                          onClick={() => handleQuantityChange(item.id, item.quantity + 1)}
                        >
                          +
                        </button>
                      </div>
                    </td>
                    <td>${item.line_total}</td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-secondary"
                        disabled={busyItemId === item.id}
                        onClick={() => handleRemove(item.id)}
                      >
                        Remove
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              marginTop: "1.25rem",
              flexWrap: "wrap",
              gap: "1rem",
            }}
          >
            <div>
              <strong>Total ({cart.item_count} items):</strong>{" "}
              <span style={{ fontSize: "1.25rem", fontWeight: 700 }}>${cart.total_amount}</span>
            </div>
            <Link to="/checkout" className="btn">
              Proceed to Checkout
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}
