import { useEffect, useState } from "react";
import { ErrorBanner, LoadingState } from "../../components/StateViews";
import { adminListOrders, adminUpdateOrderStatus } from "../../services/orderService";

const NEXT_STATUS_OPTIONS = {
  pending: ["confirmed", "cancelled"],
  confirmed: ["processing", "cancelled"],
  processing: ["shipped", "cancelled"],
  shipped: ["delivered"],
  delivered: [],
  cancelled: [],
};

export function AdminOrdersPage() {
  const [orders, setOrders] = useState([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [message, setMessage] = useState("");

  async function loadOrders() {
    setLoading(true);
    setError(null);
    try {
      const data = await adminListOrders({ status: statusFilter });
      setOrders(data.results || []);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadOrders();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter]);

  async function handleTransition(orderId, nextStatus) {
    if (!nextStatus) return;
    setError(null);
    setMessage("");
    try {
      await adminUpdateOrderStatus(orderId, nextStatus, `Updated via Admin UI`);
      setMessage(`Order updated to ${nextStatus}.`);
      await loadOrders();
    } catch (err) {
      setError(err);
    }
  }

  if (loading) return <LoadingState message="Loading orders..." />;

  return (
    <div style={{ display: "grid", gap: "1rem" }}>
      <ErrorBanner error={error} />
      {message && <div className="alert alert-success">{message}</div>}

      <div className="card">
        <div className="field" style={{ maxWidth: "240px", marginBottom: 0 }}>
          <label htmlFor="adm-order-filter">Filter by status</label>
          <select
            id="adm-order-filter"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            <option value="">All statuses</option>
            <option value="pending">Pending</option>
            <option value="confirmed">Confirmed</option>
            <option value="processing">Processing</option>
            <option value="shipped">Shipped</option>
            <option value="delivered">Delivered</option>
            <option value="cancelled">Cancelled</option>
          </select>
        </div>
      </div>

      <div className="card table-wrap">
        <h2 style={{ marginTop: 0 }}>Orders</h2>
        {orders.length === 0 ? (
          <p style={{ color: "var(--muted)" }}>No orders match this filter.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Order #</th>
                <th>Customer</th>
                <th>Total</th>
                <th>Status</th>
                <th>Transition</th>
              </tr>
            </thead>
            <tbody>
              {orders.map((order) => {
                const options = NEXT_STATUS_OPTIONS[order.status] || [];
                return (
                  <tr key={order.id}>
                    <td>{order.order_number}</td>
                    <td>{order.customer_email}</td>
                    <td>${order.total_amount}</td>
                    <td>
                      <strong>{order.status}</strong>
                    </td>
                    <td>
                      {options.length === 0 ? (
                        <span style={{ color: "var(--muted)" }}>Final state</span>
                      ) : (
                        <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
                          {options.map((nextStatus) => (
                            <button
                              key={nextStatus}
                              type="button"
                              className={
                                nextStatus === "cancelled" ? "btn btn-danger" : "btn btn-secondary"
                              }
                              onClick={() => handleTransition(order.id, nextStatus)}
                            >
                              Mark {nextStatus}
                            </button>
                          ))}
                        </div>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
