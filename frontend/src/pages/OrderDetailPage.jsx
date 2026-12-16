import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ErrorBanner, LoadingState } from "../components/StateViews";
import { getOrder } from "../services/orderService";

export function OrderDetailPage() {
  const { id } = useParams();
  const [order, setOrder] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    getOrder(id)
      .then((res) => {
        if (active) setOrder(res);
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
  }, [id]);

  if (loading) return <LoadingState message="Loading order..." />;
  if (error) return <ErrorBanner error={error} />;
  if (!order) return null;

  const addr = order.shipping_address_snapshot || {};

  return (
    <div style={{ display: "grid", gap: "1rem" }}>
      <Link to="/orders">&larr; Back to orders</Link>

      <div className="card">
        <h1 style={{ marginTop: 0 }}>Order {order.order_number}</h1>
        <p>
          <strong>Status:</strong> {order.status} · <strong>Method:</strong>{" "}
          {order.payment_method_display || order.payment_method} · <strong>Payment:</strong>{" "}
          {order.payment_status} · <strong>Total:</strong> ${order.total_amount}
        </p>
        {(order.paypal_order_id || order.paypal_capture_id) && (
          <p style={{ color: "var(--muted)", fontSize: "0.9rem" }}>
            {order.paypal_order_id && <>PayPal Order: {order.paypal_order_id} </>}
            {order.paypal_capture_id && <>· Capture ID: {order.paypal_capture_id}</>}
          </p>
        )}
        <p style={{ color: "var(--muted)", marginBottom: 0 }}>
          Shipping to: {addr.recipient_name}, {addr.line1} {addr.line2}, {addr.city} {addr.state}{" "}
          {addr.postal_code}, {addr.country}
        </p>
      </div>

      <div className="card table-wrap">
        <h2 style={{ marginTop: 0 }}>Items</h2>
        <table>
          <thead>
            <tr>
              <th>SKU</th>
              <th>Product</th>
              <th>Unit Price</th>
              <th>Qty</th>
              <th>Line Total</th>
            </tr>
          </thead>
          <tbody>
            {order.items.map((item) => (
              <tr key={item.id}>
                <td>{item.sku_snapshot}</td>
                <td>{item.name_snapshot}</td>
                <td>${item.unit_price}</td>
                <td>{item.quantity}</td>
                <td>${item.line_total}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="card">
        <h2 style={{ marginTop: 0 }}>Status History</h2>
        <ul>
          {order.status_history.map((entry) => (
            <li key={entry.id}>
              <strong>{entry.new_status}</strong> ({new Date(entry.changed_at).toLocaleString()})
              {entry.note ? ` — ${entry.note}` : ""}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
