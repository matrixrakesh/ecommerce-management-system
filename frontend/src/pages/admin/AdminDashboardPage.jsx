import { useEffect, useState } from "react";
import { ErrorBanner, LoadingState } from "../../components/StateViews";
import { getInventoryReport, getOrdersReport, getSalesReport } from "../../services/reportService";

export function AdminDashboardPage() {
  const [sales, setSales] = useState(null);
  const [orders, setOrders] = useState([]);
  const [inventory, setInventory] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    Promise.all([getSalesReport(), getOrdersReport(), getInventoryReport(5)])
      .then(([s, o, inv]) => {
        if (!active) return;
        setSales(s);
        setOrders(o);
        setInventory(inv);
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

  if (loading) return <LoadingState message="Loading operational reports..." />;
  if (error) return <ErrorBanner error={error} />;

  return (
    <div style={{ display: "grid", gap: "1rem" }}>
      <div style={{ display: "grid", gap: "1rem", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))" }}>
        <div className="card">
          <div style={{ color: "var(--muted)", fontSize: "0.85rem" }}>Total Revenue</div>
          <div style={{ fontSize: "1.6rem", fontWeight: 700 }}>${sales?.total_revenue}</div>
        </div>
        <div className="card">
          <div style={{ color: "var(--muted)", fontSize: "0.85rem" }}>Active Orders</div>
          <div style={{ fontSize: "1.6rem", fontWeight: 700 }}>{sales?.total_orders}</div>
        </div>
        <div className="card">
          <div style={{ color: "var(--muted)", fontSize: "0.85rem" }}>Average Order Value</div>
          <div style={{ fontSize: "1.6rem", fontWeight: 700 }}>${sales?.average_order_value}</div>
        </div>
        <div className="card">
          <div style={{ color: "var(--muted)", fontSize: "0.85rem" }}>Inventory Valuation</div>
          <div style={{ fontSize: "1.6rem", fontWeight: 700 }}>${inventory?.total_inventory_value}</div>
        </div>
      </div>

      <div className="card table-wrap">
        <h2 style={{ marginTop: 0 }}>Orders by Status</h2>
        {orders.length === 0 ? (
          <p style={{ color: "var(--muted)" }}>No orders recorded yet.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Status</th>
                <th>Count</th>
                <th>Total Amount</th>
              </tr>
            </thead>
            <tbody>
              {orders.map((row) => (
                <tr key={row.status}>
                  <td>{row.status}</td>
                  <td>{row.order_count}</td>
                  <td>${row.total_amount}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="card table-wrap">
        <h2 style={{ marginTop: 0 }}>
          Low Stock Items (&le; {inventory?.low_stock_threshold ?? 5})
        </h2>
        {!inventory?.low_stock_items?.length ? (
          <p style={{ color: "var(--muted)" }}>All SKUs are above the low-stock threshold.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>SKU</th>
                <th>Product</th>
                <th>On Hand</th>
              </tr>
            </thead>
            <tbody>
              {inventory.low_stock_items.map((item) => (
                <tr key={item.product_id}>
                  <td>{item.sku}</td>
                  <td>{item.name}</td>
                  <td>{item.quantity_on_hand}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
