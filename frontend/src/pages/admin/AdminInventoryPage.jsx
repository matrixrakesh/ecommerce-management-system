import { useEffect, useState } from "react";
import { ErrorBanner, LoadingState } from "../../components/StateViews";
import { adjustInventory, getInventory, getStockMovements } from "../../services/inventoryService";

export function AdminInventoryPage() {
  const [records, setRecords] = useState([]);
  const [deltas, setDeltas] = useState({});
  const [selectedMovements, setSelectedMovements] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [message, setMessage] = useState("");

  async function loadInventory() {
    setLoading(true);
    setError(null);
    try {
      const data = await getInventory();
      setRecords(data.results || []);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadInventory();
  }, []);

  async function handleAdjust(productId, reason) {
    const raw = Number(deltas[productId] || 0);
    if (!raw) {
      setError("Enter a non-zero quantity adjustment.");
      return;
    }
    setError(null);
    setMessage("");
    try {
      await adjustInventory(productId, {
        quantity_delta: raw,
        reason,
        reference: "Admin UI",
      });
      setDeltas((prev) => ({ ...prev, [productId]: "" }));
      setMessage("Inventory updated.");
      await loadInventory();
    } catch (err) {
      setError(err);
    }
  }

  async function handleViewMovements(record) {
    setError(null);
    try {
      const data = await getStockMovements(record.product_id);
      setSelectedMovements({ sku: record.sku, items: data.results || [] });
    } catch (err) {
      setError(err);
    }
  }

  if (loading) return <LoadingState message="Loading inventory..." />;

  return (
    <div style={{ display: "grid", gap: "1rem" }}>
      <ErrorBanner error={error} />
      {message && <div className="alert alert-success">{message}</div>}

      <div className="card table-wrap">
        <h2 style={{ marginTop: 0 }}>Inventory Levels</h2>
        <table>
          <thead>
            <tr>
              <th>SKU</th>
              <th>Product</th>
              <th>On Hand</th>
              <th>Adjust Delta (+/-)</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {records.map((rec) => (
              <tr key={rec.id}>
                <td>{rec.sku}</td>
                <td>{rec.product_name}</td>
                <td>
                  <strong>{rec.quantity_on_hand}</strong>
                </td>
                <td>
                  <input
                    type="number"
                    placeholder="e.g. 10 or -2"
                    style={{ width: "130px", padding: "0.35rem" }}
                    value={deltas[rec.product_id] ?? ""}
                    onChange={(e) =>
                      setDeltas((prev) => ({ ...prev, [rec.product_id]: e.target.value }))
                    }
                  />
                </td>
                <td style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
                  <button
                    type="button"
                    className="btn"
                    onClick={() => handleAdjust(rec.product_id, "restock")}
                  >
                    Restock
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => handleAdjust(rec.product_id, "adjustment")}
                  >
                    Adjust
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => handleViewMovements(rec)}
                  >
                    History
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {selectedMovements && (
        <div className="card table-wrap">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <h3 style={{ marginTop: 0 }}>Stock Movements — {selectedMovements.sku}</h3>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setSelectedMovements(null)}
            >
              Close
            </button>
          </div>
          {selectedMovements.items.length === 0 ? (
            <p style={{ color: "var(--muted)" }}>No stock movements recorded.</p>
          ) : (
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Delta</th>
                  <th>Reason</th>
                  <th>Reference</th>
                  <th>By</th>
                </tr>
              </thead>
              <tbody>
                {selectedMovements.items.map((m) => (
                  <tr key={m.id}>
                    <td>{new Date(m.created_at).toLocaleString()}</td>
                    <td>{m.quantity_delta > 0 ? `+${m.quantity_delta}` : m.quantity_delta}</td>
                    <td>{m.reason}</td>
                    <td>{m.reference || "-"}</td>
                    <td>{m.created_by_email || "-"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  );
}
