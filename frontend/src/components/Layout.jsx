import { useEffect, useState } from "react";
import { Link, Outlet, useNavigate, useSearchParams } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { useCart } from "../hooks/useCart";
import { getBrands, getCategoryMenu } from "../services/catalogService";
import { BrandLogo } from "./BrandLogo";
import { Footer } from "./Footer";
import styles from "./Layout.module.css";

export function Layout() {
  const { user, logout } = useAuth();
  const { cart } = useCart();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const [menuTree, setMenuTree] = useState([]);
  const [brands, setBrands] = useState([]);
  const [openMenuSlug, setOpenMenuSlug] = useState(null);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [searchText, setSearchText] = useState(() => searchParams.get("search") || "");

  useEffect(() => {
    getCategoryMenu()
      .then((data) => setMenuTree(Array.isArray(data) ? data : []))
      .catch(() => {});
    getBrands()
      .then((data) => setBrands(Array.isArray(data) ? data : []))
      .catch(() => {});
  }, []);

  async function handleLogout() {
    await logout();
    navigate("/");
  }

  function handleSearchSubmit(e) {
    e.preventDefault();
    const trimmed = searchText.trim();
    navigate(trimmed ? `/?search=${encodeURIComponent(trimmed)}` : "/");
    setOpenMenuSlug(null);
    setMobileMenuOpen(false);
  }

  const activeDepartment = menuTree.find((d) => d.slug === openMenuSlug);

  return (
    <div>
      <header className={styles.header} onMouseLeave={() => setOpenMenuSlug(null)}>
        <div className={`container ${styles.topBar}`}>
          <Link to="/" className={styles.brand} onClick={() => setOpenMenuSlug(null)}>
            <BrandLogo />
          </Link>

          <form className={styles.searchForm} onSubmit={handleSearchSubmit} role="search">
            <input
              type="search"
              className={styles.searchInput}
              placeholder="Search brands, products, SKUs..."
              aria-label="Search products"
              value={searchText}
              onChange={(e) => setSearchText(e.target.value)}
            />
            <button type="submit" className={styles.searchBtn}>
              Search
            </button>
          </form>

          <div className={styles.links}>
            {user && (
              <>
                <Link to="/cart">Cart ({cart?.item_count ?? 0})</Link>
                <Link to="/orders">Orders</Link>
                <Link to="/account">Account</Link>
              </>
            )}
            {user?.is_staff && <Link to="/admin">Admin</Link>}
            {user ? (
              <button type="button" className="btn btn-secondary" onClick={handleLogout}>
                Sign out
              </button>
            ) : (
              <>
                <Link to="/login">Sign in</Link>
                <Link to="/register" className="btn">
                  Register
                </Link>
              </>
            )}
          </div>
        </div>

        <nav className={styles.menuBar} aria-label="Department navigation">
          <div className="container">
            <button
              type="button"
              className={styles.mobileToggle}
              onClick={() => setMobileMenuOpen((v) => !v)}
            >
              {mobileMenuOpen ? "Close Menu" : "Departments"}
            </button>

            <div
              className={`${styles.menuInner} ${
                mobileMenuOpen ? "" : styles.menuLinksHidden
              }`}
            >
              <Link
                to="/?ordering=-created_at"
                className={styles.menuLink}
                onMouseEnter={() => setOpenMenuSlug(null)}
                onClick={() => setMobileMenuOpen(false)}
              >
                New In
              </Link>

              {menuTree.map((dept) => (
                <div
                  key={dept.id}
                  className={styles.menuTriggerWrap}
                  onMouseEnter={() => setOpenMenuSlug(dept.slug)}
                >
                  <Link
                    to={`/?category=${encodeURIComponent(dept.slug)}`}
                    className={`${styles.menuLink} ${
                      openMenuSlug === dept.slug ? styles.menuLinkActive : ""
                    }`}
                    onClick={() => {
                      setOpenMenuSlug(null);
                      setMobileMenuOpen(false);
                    }}
                  >
                    {dept.name}
                  </Link>
                </div>
              ))}

              <div
                className={styles.menuTriggerWrap}
                onMouseEnter={() => setOpenMenuSlug("brands")}
              >
                <button
                  type="button"
                  className={`${styles.menuLink} ${
                    openMenuSlug === "brands" ? styles.menuLinkActive : ""
                  }`}
                  onClick={() =>
                    setOpenMenuSlug((prev) => (prev === "brands" ? null : "brands"))
                  }
                >
                  Brands
                </button>
              </div>

              <Link
                to="/?ordering=price"
                className={`${styles.menuLink} ${styles.clearanceLink}`}
                onMouseEnter={() => setOpenMenuSlug(null)}
                onClick={() => setMobileMenuOpen(false)}
              >
                Clearance
              </Link>

              {activeDepartment && activeDepartment.children?.length > 0 && (
                <div className={styles.megaPanel} role="region" aria-label={`${activeDepartment.name} menu`}>
                  <div className={styles.megaGrid}>
                    {activeDepartment.children.map((group) => (
                      <div key={group.id}>
                        <Link
                          to={`/?category=${encodeURIComponent(group.slug)}`}
                          className={styles.groupHeading}
                          onClick={() => {
                            setOpenMenuSlug(null);
                            setMobileMenuOpen(false);
                          }}
                        >
                          {group.name}
                        </Link>
                        {group.children?.length > 0 && (
                          <ul className={styles.leafList}>
                            {group.children.map((leaf) => (
                              <li key={leaf.id}>
                                <Link
                                  to={`/?category=${encodeURIComponent(leaf.slug)}`}
                                  className={styles.leafLink}
                                  onClick={() => {
                                    setOpenMenuSlug(null);
                                    setMobileMenuOpen(false);
                                  }}
                                >
                                  {leaf.name}
                                </Link>
                              </li>
                            ))}
                          </ul>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {openMenuSlug === "brands" && brands.length > 0 && (
                <div className={styles.megaPanel} role="region" aria-label="Brands menu">
                  <div className={styles.groupHeading}>Featured Brands</div>
                  <div className={styles.megaGrid}>
                    {brands.map((brandName) => (
                      <Link
                        key={brandName}
                        to={`/?brand=${encodeURIComponent(brandName)}`}
                        className={styles.leafLink}
                        onClick={() => {
                          setOpenMenuSlug(null);
                          setMobileMenuOpen(false);
                        }}
                      >
                        {brandName}
                      </Link>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </nav>
      </header>

      <main className={`container ${styles.main}`}>
        <Outlet />
      </main>

      <Footer />
    </div>
  );
}
