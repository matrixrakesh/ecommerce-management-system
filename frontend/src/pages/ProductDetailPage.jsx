import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ErrorBanner, LoadingState } from "../components/StateViews";
import { useAuth } from "../hooks/useAuth";
import { useCart } from "../hooks/useCart";
import { getProduct } from "../services/catalogService";

export function ProductDetailPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const { addItem } = useCart();

  const [product, setProduct] = useState(null);
  const [quantity, setQuantity] = useState(1);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    getProduct(id)
      .then((data) => {
        if (active) setProduct(data);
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

  async function handleAdd(e) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setSuccess("");
    try {
      await addItem(product.id, Number(quantity));
      setSuccess("Added to your cart.");
    } catch (err) {
      setError(err);
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) return <LoadingState message="Loading product..." />;
  if (error && !product) return <ErrorBanner error={error} />;
  if (!product) return null;

  const inStock = product.quantity_on_hand > 0;

  return (
    <div className="card">
      <Link to="/">&larr; Back to catalog</Link>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))",
          gap: "1.5rem",
          marginTop: "1rem",
        }}
      >
        <div>
          {product.images?.[0]?.image ? (
            <img
              src={product.images[0].image}
              alt={product.images[0].alt_text || product.name}
              style={{ width: "100%", borderRadius: "8px", maxHeight: "360px", objectFit: "cover" }}
            />
          ) : (
            <div
              style={{
                width: "100%",
                height: "280px",
                background: "#eef1f6",
                borderRadius: "8px",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                color: "var(--muted)",
              }}
            >
              No image available
            </div>
          )}
        </div>

        <div>
          <p style={{ color: "var(--muted)", margin: 0 }}>
            {product.brand ? `${product.brand} · ` : ""}
            {product.category_name} · SKU: {product.sku}
          </p>
          <h1 style={{ marginTop: "0.25rem" }}>{product.name}</h1>
          <p style={{ fontSize: "1.5rem", fontWeight: 700 }}>${product.price}</p>
          <p>{product.description || "No description provided."}</p>
          <p style={{ color: inStock ? "var(--success)" : "var(--danger)", fontWeight: 600 }}>
            {inStock ? `${product.quantity_on_hand} units available` : "Currently out of stock"}
          </p>

          <ErrorBanner error={error} />
          {success && (
            <div className="alert alert-success" role="status">
              {success} <Link to="/cart">View cart</Link>
            </div>
          )}

          {user ? (
            <form onSubmit={handleAdd} style={{ display: "flex", gap: "0.75rem", alignItems: "flex-end" }}>
              <div className="field" style={{ marginBottom: 0, width: "110px" }}>
                <label htmlFor="detail-qty">Quantity</label>
                <input
                  id="detail-qty"
                  type="number"
                  min={1}
                  max={Math.max(1, product.quantity_on_hand)}
                  value={quantity}
                  onChange={(e) => setQuantity(e.target.value)}
                  disabled={!inStock}
                />
              </div>
              <button type="submit" className="btn" disabled={!inStock || submitting}>
                {submitting ? "Adding..." : "Add to Cart"}
              </button>
            </form>
          ) : (
            <Link to="/login" className="btn">
              Sign in to purchase
            </Link>
          )}
        </div>
      </div>
    </div>
  );
}
