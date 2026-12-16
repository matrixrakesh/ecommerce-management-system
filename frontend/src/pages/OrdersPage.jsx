import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { EmptyState, ErrorBanner, LoadingState } from "../components/StateViews";
import { getOrders } from "../services/orderService";

export function OrdersPage() {
  const [data, setData] = useState({ count: 0, results: [], next: null, previous: null });
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    getOrders(page)
      .then((res) => {
        if (active) setData(res);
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
  }, [page]);

  if (loading) return <LoadingState message="Loading orders..." />;

  return (
    <div>
      <h1 style={{ marginTop: 0 }}>My Orders</h1>
      <ErrorBanner error={error} />

      {data.results.length === 0 ? (
        <EmptyState
          title="No orders yet"
          description="Place your first order from your shopping cart."
          action={
            <Link to="/" className="btn">
              Shop Catalog
            </Link>
          }
        />
      ) : (
        <div className="card table-wrap">
          <table>
            <thead>
              <tr>
                <th>Order #</th>
                <th>Status</th>
                <th>Payment</th>
                <th>Total</th>
                <th>Date</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {data.results.map((order) => (
                <tr key={order.id}>
                  <td>{order.order_number}</td>
                  <td>{order.status}</td>
                  <td>
                    {order.payment_method_display || order.payment_method} ({order.payment_status})
                  </td>
                  <td>${order.total_amount}</td>
                  <td>{new Date(order.created_at).toLocaleDateString()}</td>
                  <td>
                    <Link to={`/orders/${order.id}`}>Details</Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          <div style={{ display: "flex", justifyContent: "space-between", marginTop: "1rem" }}>
            <button
              type="button"
              className="btn btn-secondary"
              disabled={!data.previous}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
            >
              Previous
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              disabled={!data.next}
              onClick={() => setPage((p) => p + 1)}
            >
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
