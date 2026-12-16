import { useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import styles from "./Footer.module.css";

export function Footer() {
  const { user } = useAuth();
  const [email, setEmail] = useState("");
  const [subscribedMessage, setSubscribedMessage] = useState("");

  function handleSubscribe(e) {
    e.preventDefault();
    if (!email.trim()) return;
    setSubscribedMessage(`Thanks! ${email.trim()} has been added to demo sale alerts.`);
    setEmail("");
  }

  return (
    <footer aria-label="Site footer">
      <div className={styles.newsletterBand}>
        <div className={`container ${styles.newsletterInner}`}>
          <div>
            <h2 className={styles.newsletterTitle}>Exclusive Member Flash Sales</h2>
            <p className={styles.newsletterSub}>
              Sign up for new designer arrivals, seasonal edits, and outlet price drops.
            </p>
          </div>

          <div style={{ flex: "1 1 300px", maxWidth: "440px" }}>
            <form className={styles.newsletterForm} onSubmit={handleSubscribe}>
              <input
                type="email"
                className={styles.newsletterInput}
                placeholder="Enter your email address..."
                aria-label="Newsletter email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
              <button type="submit" className="btn">
                Subscribe
              </button>
            </form>
            {subscribedMessage && (
              <p
                role="status"
                style={{ margin: "0.45rem 0 0", fontSize: "0.85rem", color: "var(--success)" }}
              >
                {subscribedMessage}
              </p>
            )}
          </div>
        </div>
      </div>

      <div className={styles.footerDark}>
        <div className="container">
          <div className={styles.columns}>
            <div>
              <h3 className={styles.colHeading}>Departments</h3>
              <ul className={styles.linkList}>
                <li>
                  <Link to="/?ordering=-created_at" className={styles.footerLink}>
                    New In
                  </Link>
                </li>
                <li>
                  <Link to="/?category=women" className={styles.footerLink}>
                    Women
                  </Link>
                </li>
                <li>
                  <Link to="/?category=men" className={styles.footerLink}>
                    Men
                  </Link>
                </li>
                <li>
                  <Link to="/?category=kids" className={styles.footerLink}>
                    Kids
                  </Link>
                </li>
                <li>
                  <Link to="/?category=home" className={styles.footerLink}>
                    Home &amp; Furniture
                  </Link>
                </li>
                <li>
                  <Link to="/?category=beauty" className={styles.footerLink}>
                    Beauty
                  </Link>
                </li>
                <li>
                  <Link to="/?ordering=price" className={styles.footerLink}>
                    Clearance
                  </Link>
                </li>
              </ul>
            </div>

            <div>
              <h3 className={styles.colHeading}>Help &amp; Legals</h3>
              <ul className={styles.linkList}>
                <li>
                  <Link to="/info/customer-services" className={styles.footerLink}>
                    Customer Services
                  </Link>
                </li>
                <li>
                  <Link to="/info/delivery" className={styles.footerLink}>
                    Delivery Information
                  </Link>
                </li>
                <li>
                  <Link to="/info/returns" className={styles.footerLink}>
                    Returns &amp; Refunds
                  </Link>
                </li>
                <li>
                  <Link to="/info/terms" className={styles.footerLink}>
                    Terms &amp; Conditions
                  </Link>
                </li>
                <li>
                  <Link to="/info/privacy" className={styles.footerLink}>
                    Privacy &amp; Cookies
                  </Link>
                </li>
              </ul>
            </div>

            <div>
              <h3 className={styles.colHeading}>The Company</h3>
              <ul className={styles.linkList}>
                <li>
                  <Link to="/info/about" className={styles.footerLink}>
                    About StoreHub
                  </Link>
                </li>
                <li>
                  <Link to="/orders" className={styles.footerLink}>
                    Track My Order
                  </Link>
                </li>
                <li>
                  <Link to="/account" className={styles.footerLink}>
                    My Account
                  </Link>
                </li>
                <li>
                  <Link to="/cart" className={styles.footerLink}>
                    Shopping Bag
                  </Link>
                </li>
                {user?.is_staff && (
                  <li>
                    <Link to="/admin" className={styles.footerLink}>
                      Store Admin
                    </Link>
                  </li>
                )}
              </ul>
            </div>

            <div>
              <h3 className={styles.colHeading}>Contact &amp; Payments</h3>
              <p style={{ margin: "0 0 0.5rem", fontSize: "0.9rem", color: "#9ca3af" }}>
                Need help? Email{" "}
                <a href="mailto:customerservice@storehub.example" className={styles.footerLink}>
                  customerservice@storehub.example
                </a>
              </p>
              <p style={{ margin: "0 0 0.5rem", fontSize: "0.85rem", color: "#9ca3af" }}>
                Mon–Fri, 9:00am – 5:30pm
              </p>
              <div className={styles.paymentBadges} aria-label="Accepted payment methods">
                <span className={styles.badge}>PayPal</span>
                <span className={styles.badge}>PayPal Express</span>
                <span className={styles.badge}>Cash on Delivery</span>
              </div>
            </div>
          </div>

          <div className={styles.bottomBar}>
            <span>&copy; 2026 StoreHub Designer Outlet. All rights reserved.</span>
            <span>Single-Store E-commerce Management System (Django + React + MySQL)</span>
          </div>
        </div>
      </div>
    </footer>
  );
}
