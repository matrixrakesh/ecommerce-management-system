import { useEffect, useState } from "react";
import { ErrorBanner, LoadingState } from "../../components/StateViews";
import {
  adminCreateCategory,
  adminCreateProduct,
  adminListCategories,
  adminListProducts,
  adminUpdateProduct,
} from "../../services/catalogService";

export function AdminCatalogPage() {
  const [categories, setCategories] = useState([]);
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [message, setMessage] = useState("");

  const [catForm, setCatForm] = useState({
    parent: "",
    name: "",
    slug: "",
    description: "",
    display_order: 0,
    show_in_menu: true,
    is_active: true,
  });
  const [prodForm, setProdForm] = useState({
    category: "",
    brand: "",
    sku: "",
    name: "",
    price: "",
    description: "",
    is_active: true,
  });

  async function loadCatalog() {
    setLoading(true);
    setError(null);
    try {
      const [catData, prodData] = await Promise.all([adminListCategories(), adminListProducts()]);
      const cats = Array.isArray(catData) ? catData : catData.results || [];
      setCategories(cats);
      setProducts(prodData.results || []);
      if (cats.length > 0 && !prodForm.category) {
        setProdForm((p) => ({ ...p, category: String(cats[0].id) }));
      }
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadCatalog();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function handleCreateCategory(e) {
    e.preventDefault();
    setError(null);
    setMessage("");
    try {
      await adminCreateCategory({
        ...catForm,
        parent: catForm.parent ? Number(catForm.parent) : null,
        display_order: Number(catForm.display_order || 0),
      });
      setCatForm({
        parent: "",
        name: "",
        slug: "",
        description: "",
        display_order: 0,
        show_in_menu: true,
        is_active: true,
      });
      setMessage("Category created.");
      await loadCatalog();
    } catch (err) {
      setError(err);
    }
  }

  async function handleCreateProduct(e) {
    e.preventDefault();
    setError(null);
    setMessage("");
    try {
      await adminCreateProduct({
        ...prodForm,
        category: Number(prodForm.category),
      });
      setProdForm((p) => ({ ...p, sku: "", name: "", price: "", description: "" }));
      setMessage("Product created.");
      await loadCatalog();
    } catch (err) {
      setError(err);
    }
  }

  async function handleToggleActive(product) {
    setError(null);
    try {
      await adminUpdateProduct(product.id, { is_active: !product.is_active });
      await loadCatalog();
    } catch (err) {
      setError(err);
    }
  }

  if (loading) return <LoadingState message="Loading admin catalog..." />;

  return (
    <div style={{ display: "grid", gap: "1rem" }}>
      <ErrorBanner error={error} />
      {message && <div className="alert alert-success">{message}</div>}

      <div style={{ display: "grid", gap: "1rem", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))" }}>
        <div className="card">
          <h2 style={{ marginTop: 0 }}>Create Category</h2>
          <form onSubmit={handleCreateCategory}>
            <div className="field">
              <label htmlFor="adm-cat-parent">Parent Category (optional)</label>
              <select
                id="adm-cat-parent"
                value={catForm.parent}
                onChange={(e) => setCatForm({ ...catForm, parent: e.target.value })}
              >
                <option value="">Top-level department</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.parent_name ? `${c.parent_name} > ${c.name}` : c.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="adm-cat-name">Name</label>
              <input
                id="adm-cat-name"
                required
                value={catForm.name}
                onChange={(e) => setCatForm({ ...catForm, name: e.target.value })}
              />
            </div>
            <div className="field">
              <label htmlFor="adm-cat-slug">Slug (optional)</label>
              <input
                id="adm-cat-slug"
                value={catForm.slug}
                onChange={(e) => setCatForm({ ...catForm, slug: e.target.value })}
              />
            </div>
            <button type="submit" className="btn">
              Add Category
            </button>
          </form>
        </div>

        <div className="card">
          <h2 style={{ marginTop: 0 }}>Create Product</h2>
          <form onSubmit={handleCreateProduct}>
            <div className="field">
              <label htmlFor="adm-prod-cat">Category</label>
              <select
                id="adm-prod-cat"
                value={prodForm.category}
                onChange={(e) => setProdForm({ ...prodForm, category: e.target.value })}
                required
              >
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.parent_name ? `${c.parent_name} > ${c.name}` : c.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="adm-prod-brand">Brand</label>
              <input
                id="adm-prod-brand"
                value={prodForm.brand}
                onChange={(e) => setProdForm({ ...prodForm, brand: e.target.value })}
              />
            </div>
            <div className="field">
              <label htmlFor="adm-prod-sku">SKU</label>
              <input
                id="adm-prod-sku"
                required
                value={prodForm.sku}
                onChange={(e) => setProdForm({ ...prodForm, sku: e.target.value })}
              />
            </div>
            <div className="field">
              <label htmlFor="adm-prod-name">Name</label>
              <input
                id="adm-prod-name"
                required
                value={prodForm.name}
                onChange={(e) => setProdForm({ ...prodForm, name: e.target.value })}
              />
            </div>
            <div className="field">
              <label htmlFor="adm-prod-price">Price</label>
              <input
                id="adm-prod-price"
                type="number"
                step="0.01"
                min="0"
                required
                value={prodForm.price}
                onChange={(e) => setProdForm({ ...prodForm, price: e.target.value })}
              />
            </div>
            <button type="submit" className="btn" disabled={categories.length === 0}>
              Add Product
            </button>
          </form>
        </div>
      </div>

      <div className="card table-wrap">
        <h2 style={{ marginTop: 0 }}>Products</h2>
        <table>
          <thead>
            <tr>
              <th>SKU</th>
              <th>Name</th>
              <th>Category</th>
              <th>Price</th>
              <th>Stock</th>
              <th>Status</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {products.map((p) => (
              <tr key={p.id}>
                <td>{p.sku}</td>
                <td>{p.name}</td>
                <td>{p.category_name}</td>
                <td>${p.price}</td>
                <td>{p.quantity_on_hand}</td>
                <td>{p.is_active ? "Active" : "Inactive"}</td>
                <td>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => handleToggleActive(p)}
                  >
                    {p.is_active ? "Deactivate" : "Activate"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
