import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { EmptyState, ErrorBanner, LoadingState } from "../components/StateViews";
import { useAuth } from "../hooks/useAuth";
import { useCart } from "../hooks/useCart";
import { getBrands, getCategories, getProducts } from "../services/catalogService";
import styles from "./CatalogPage.module.css";

export function CatalogPage() {
  const { user } = useAuth();
  const { addItem } = useCart();
  const [searchParams, setSearchParams] = useSearchParams();

  const search = searchParams.get("search") || "";
  const category = searchParams.get("category") || "";
  const brand = searchParams.get("brand") || "";
  const ordering = searchParams.get("ordering") || "-created_at";
  const page = Number(searchParams.get("page") || "1");

  const [categories, setCategories] = useState([]);
  const [brands, setBrands] = useState([]);
  const [productsData, setProductsData] = useState({ count: 0, results: [], next: null, previous: null });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [feedback, setFeedback] = useState("");

  useEffect(() => {
    getCategories()
      .then((data) => setCategories(Array.isArray(data) ? data : data.results || []))
      .catch(() => {});
    getBrands()
      .then((data) => setBrands(Array.isArray(data) ? data : []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    getProducts({ search, category, brand, ordering, page })
      .then((data) => {
        if (active) setProductsData(data);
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
  }, [search, category, brand, ordering, page]);

  const activeCategoryObj = useMemo(
    () => categories.find((c) => c.slug === category),
    [categories, category]
  );

  function updateParam(key, value) {
    const next = new URLSearchParams(searchParams);
    if (value) {
      next.set(key, String(value));
    } else {
      next.delete(key);
    }
    if (key !== "page") {
      next.delete("page");
    }
    setSearchParams(next);
  }

  function clearFilters() {
    setSearchParams(new URLSearchParams());
  }

  async function handleQuickAdd(productId) {
    setFeedback("");
    setError(null);
    try {
      await addItem(productId, 1);
      setFeedback("Item added to cart.");
    } catch (err) {
      setError(err);
    }
  }

  const explicitOrdering = searchParams.get("ordering");
  const pageHeading = activeCategoryObj
    ? activeCategoryObj.name
    : brand
      ? brand
      : explicitOrdering === "price"
        ? "Clearance & Best Value"
        : explicitOrdering === "-created_at"
          ? "New Products"
          : "";

  return (
    <div>
      {(pageHeading || category || brand || search) && (
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "baseline",
            flexWrap: "wrap",
            gap: "0.75rem",
          }}
        >
          {pageHeading ? <h1 style={{ marginTop: 0 }}>{pageHeading}</h1> : <span />}
          {(category || brand || search) && (
            <button type="button" className="btn btn-secondary" onClick={clearFilters}>
              Clear Filters
            </button>
          )}
        </div>
      )}

      <div className={`card ${styles.filters}`}>
        <div className="field" style={{ marginBottom: 0 }}>
          <label htmlFor="catalog-search">Search</label>
          <input
            id="catalog-search"
            type="search"
            placeholder="Search products, brands, or SKU..."
            value={search}
            onChange={(e) => updateParam("search", e.target.value)}
          />
        </div>

        <div className="field" style={{ marginBottom: 0 }}>
          <label htmlFor="catalog-category">Category</label>
          <select
            id="catalog-category"
            value={category}
            onChange={(e) => updateParam("category", e.target.value)}
          >
            <option value="">All departments</option>
            {categories.map((c) => (
              <option key={c.id} value={c.slug}>
                {c.parent_name ? `${c.parent_name} > ${c.name}` : c.name}
              </option>
            ))}
          </select>
        </div>

        <div className="field" style={{ marginBottom: 0 }}>
          <label htmlFor="catalog-brand">Brand</label>
          <select
            id="catalog-brand"
            value={brand}
            onChange={(e) => updateParam("brand", e.target.value)}
          >
            <option value="">All brands</option>
            {brands.map((b) => (
              <option key={b} value={b}>
                {b}
              </option>
            ))}
          </select>
        </div>

        <div className="field" style={{ marginBottom: 0 }}>
          <label htmlFor="catalog-sort">Sort by</label>
          <select
            id="catalog-sort"
            value={ordering}
            onChange={(e) => updateParam("ordering", e.target.value)}
          >
            <option value="-created_at">New In</option>
            <option value="price">Price: Low to High</option>
            <option value="-price">Price: High to Low</option>
            <option value="name">Name: A-Z</option>
          </select>
        </div>
      </div>

      {feedback && (
        <div className="alert alert-success" role="status">
          {feedback}
        </div>
      )}
      <ErrorBanner error={error} />

      {loading ? (
        <LoadingState message="Loading products..." />
      ) : productsData.results.length === 0 ? (
        <EmptyState
          title="No products found"
          description="Try clearing your search or selecting another department."
          action={
            (category || brand || search) && (
              <button type="button" className="btn btn-secondary" onClick={clearFilters}>
                Show All Products
              </button>
            )
          }
        />
      ) : (
        <>
          <div className={styles.grid}>
            {productsData.results.map((product) => {
              const primaryImg = product.images?.[0]?.image;
              const inStock = product.quantity_on_hand > 0;
              return (
                <article key={product.id} className={`card ${styles.productCard}`}>
                  <div>
                    <Link
                      to={`/products/${product.id}`}
                      className={styles.thumbLink}
                      aria-label={`View ${product.name}`}
                    >
                      {primaryImg ? (
                        <img src={primaryImg} alt={product.name} className={styles.thumb} />
                      ) : (
                        <div className={styles.thumb} aria-hidden="true" />
                      )}
                    </Link>
                    <div className={styles.meta} style={{ marginTop: "0.6rem" }}>
                      {product.brand ? `${product.brand} · ` : ""}
                      {product.category_name}
                    </div>
                    <h2 style={{ fontSize: "1.05rem", margin: "0.25rem 0" }}>
                      <Link to={`/products/${product.id}`}>{product.name}</Link>
                    </h2>
                  </div>

                  <div>
                    <div className={styles.price}>${product.price}</div>
                    <div className={styles.meta} style={{ marginBottom: "0.6rem" }}>
                      {inStock ? `${product.quantity_on_hand} in stock` : "Out of stock"}
                    </div>
                    {user ? (
                      <button
                        type="button"
                        className="btn"
                        style={{ width: "100%" }}
                        disabled={!inStock}
                        onClick={() => handleQuickAdd(product.id)}
                      >
                        {inStock ? "Add to Cart" : "Out of Stock"}
                      </button>
                    ) : (
                      <Link
                        to={`/products/${product.id}`}
                        className="btn btn-secondary"
                        style={{ width: "100%" }}
                      >
                        View Details
                      </Link>
                    )}
                  </div>
                </article>
              );
            })}
          </div>

          <div className={styles.pagination}>
            <button
              type="button"
              className="btn btn-secondary"
              disabled={!productsData.previous}
              onClick={() => updateParam("page", Math.max(1, page - 1))}
            >
              Previous
            </button>
            <span>
              Page {page} ({productsData.count} total)
            </span>
            <button
              type="button"
              className="btn btn-secondary"
              disabled={!productsData.next}
              onClick={() => updateParam("page", page + 1)}
            >
              Next
            </button>
          </div>
        </>
      )}
    </div>
  );
}
