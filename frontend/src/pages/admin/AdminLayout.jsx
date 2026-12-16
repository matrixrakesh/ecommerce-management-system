import { NavLink, Outlet } from "react-router-dom";

const navLinkStyle = ({ isActive }) => ({
  padding: "0.4rem 0.75rem",
  borderRadius: "6px",
  fontWeight: 600,
  background: isActive ? "var(--primary)" : "#fff",
  color: isActive ? "#fff" : "var(--text)",
  border: "1px solid var(--border)",
});

export function AdminLayout() {
  return (
    <div style={{ display: "grid", gap: "1rem" }}>
      <div className="card" style={{ display: "flex", gap: "0.6rem", flexWrap: "wrap", alignItems: "center" }}>
        <strong style={{ marginRight: "0.5rem" }}>Store Admin</strong>
        <NavLink to="/admin" end style={navLinkStyle}>
          Reports
        </NavLink>
        <NavLink to="/admin/catalog" style={navLinkStyle}>
          Catalog
        </NavLink>
        <NavLink to="/admin/inventory" style={navLinkStyle}>
          Inventory
        </NavLink>
        <NavLink to="/admin/orders" style={navLinkStyle}>
          Orders
        </NavLink>
      </div>
      <Outlet />
    </div>
  );
}
