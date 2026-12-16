import { Link, useParams } from "react-router-dom";
import styles from "./InfoPage.module.css";

const CMS_PAGES = {
  "customer-services": {
    title: "Customer Services",
    updated: "Updated December 2026",
    lead: "Our UK-based member support team is here to assist with orders, sizing advice, delivery updates, and account queries.",
    highlights: [
      { value: "Mon–Fri", label: "9:00am – 5:30pm GMT" },
      { value: "< 24 hrs", label: "Typical email response" },
      { value: "+44 20 7946 0192", label: "Synthetic Demo Helpline" },
    ],
    sections: [
      {
        heading: "Contact Channels",
        paragraphs: [
          "Email us anytime at customerservice@storehub.example with your order number (e.g. ORD-20261215-XXXX) so we can locate your purchase immediately.",
          "Live order status, tracking milestones, and item snapshots are available 24/7 inside My Orders once signed in.",
        ],
      },
      {
        heading: "Frequently Asked Questions",
        list: [
          "Where is my order? Visit My Orders to view live status transitions (Pending -> Confirmed -> Processing -> Shipped -> Delivered).",
          "Can I cancel an order? Orders can be cancelled prior to shipment by our support or store administration team, which automatically restores stock.",
          "Which payment methods are supported? StoreHub supports Cash on Delivery (COD), PayPal Standard, and PayPal Express Checkout on the checkout page.",
          "How do I update my delivery address? Manage your saved addresses anytime under Account -> Saved Addresses.",
        ],
      },
    ],
  },
  delivery: {
    title: "Delivery Information",
    updated: "Updated December 2026",
    lead: "Tracked courier delivery across the UK and selected international destinations directly from our single-store fulfilment hub.",
    table: {
      headers: ["Service", "Estimated Timeframe", "Fee", "Notes"],
      rows: [
        ["Standard Tracked Delivery", "3–5 working days", "$4.95 (Free over $120)", "Dispatched within 24 hours of order confirmation"],
        ["Express Next-Day Courier", "1–2 working days", "$8.95", "Order before 2:00pm Mon–Thu for next-day dispatch"],
        ["Home & Furniture Delivery", "5–10 working days", "$19.95", "Two-person room-of-choice courier booking"],
        ["International Tracked", "6–10 working days", "$16.00", "Tracked airmail with customs summary included"],
      ],
    },
    sections: [
      {
        heading: "Dispatch & Stock Allocation",
        paragraphs: [
          "Inventory is verified and allocated atomically at checkout so items shown in stock during order placement are reserved exclusively for your parcel.",
          "Once dispatched, your order status moves to Shipped in Order History.",
        ],
      },
      {
        heading: "Missed Deliveries",
        list: [
          "Couriers attempt up to two deliveries before holding parcels at a local collection depot for 7 days.",
          "Ensure your shipping address and recipient name are accurate in your Account address book prior to checkout.",
        ],
      },
    ],
  },
  returns: {
    title: "Returns & Refunds",
    updated: "Updated December 2026",
    lead: "Shop with confidence — return eligible unworn or unused items within 28 days of delivery for a full refund.",
    highlights: [
      { value: "28 Days", label: "Standard return window" },
      { value: "3–5 Days", label: "Refund processing after receipt" },
      { value: "100%", label: "Stock restored on cancellation" },
    ],
    sections: [
      {
        heading: "How to Return an Item",
        list: [
          "1. Check your order number on the My Orders page.",
          "2. Repack items unworn, unwashed, and with original tags and packaging intact.",
          "3. Contact customerservice@storehub.example with your order number to receive a prepaid returns label.",
          "4. Drop the parcel at your nearest courier point and retain your receipt until your refund clears.",
        ],
      },
      {
        heading: "Exceptions & Pre-Shipment Cancellations",
        paragraphs: [
          "For hygiene reasons, opened beauty, fragrance, and pierced jewellery items cannot be returned unless faulty.",
          "If your order has not yet reached Shipped status, our staff team can cancel it immediately and restore inventory back to the store.",
        ],
      },
    ],
  },
  terms: {
    title: "Terms & Conditions",
    updated: "Updated December 2026",
    lead: "These sample terms govern the use of the StoreHub Designer Outlet demo storefront and order placement workflows.",
    sections: [
      {
        heading: "1. About This Storefront",
        paragraphs: [
          "StoreHub is a portfolio e-commerce management system operating as a single-store outlet using synthetic product catalogue and demo customer data.",
        ],
      },
      {
        heading: "2. Pricing, Stock & Order Acceptance",
        list: [
          "All product prices and cart totals are calculated strictly on the server at checkout.",
          "Submitting checkout locks inventory records inside a database transaction; if an item sells out simultaneously, the transaction rolls back without charging or creating a partial order.",
          "Historical orders store immutable snapshots of SKU, product title, unit price, and shipping address.",
        ],
      },
      {
        heading: "3. Payment Methods",
        paragraphs: [
          "Customers may select Cash on Delivery (COD), PayPal Standard, or PayPal Express Checkout during checkout. Never enter real production payment-card numbers into demo forms.",
        ],
      },
      {
        heading: "4. Account Responsibilities",
        paragraphs: [
          "Customers are responsible for maintaining accurate delivery addresses and keeping account passwords confidential. Staff administration routes are restricted to authorized personnel.",
        ],
      },
    ],
  },
  privacy: {
    title: "Privacy & Cookies",
    updated: "Updated December 2026",
    lead: "We take data minimization and session security seriously. Below is a clear summary of how StoreHub handles account data and cookies.",
    table: {
      headers: ["Cookie / Storage", "Purpose", "Retention", "Security Flag"],
      rows: [
        ["refresh_token", "Maintains signed-in JWT session across page reloads", "7 days (rotated on refresh)", "HttpOnly, SameSite=Lax"],
        ["In-memory access token", "Authorizes API requests during active tab session", "15 minutes (cleared on close)", "Never stored in localStorage"],
      ],
    },
    sections: [
      {
        heading: "Data We Store",
        list: [
          "Account credentials: email address and salted, hashed password (never plain text).",
          "Profile & delivery details: full name, optional phone number, and saved shipping addresses.",
          "Order snapshots: order items, totals, and delivery address snapshot required for order history.",
        ],
      },
      {
        heading: "Demo Environment Notice",
        paragraphs: [
          "This portfolio application is intended strictly for synthetic test data. Do not submit real personal sensitive data or production financial credentials.",
        ],
      },
    ],
  },
  about: {
    title: "About StoreHub",
    updated: "Established 2026",
    lead: "StoreHub is a members-inspired designer outlet bringing curated Women, Men, Kids, Home, and Beauty edits together in one streamlined storefront.",
    highlights: [
      { value: "5", label: "Core Shopping Departments" },
      { value: "59", label: "Hierarchical Categories" },
      { value: "48+", label: "Curated Branded Products" },
    ],
    sections: [
      {
        heading: "Our Curated Outlet Model",
        paragraphs: [
          "Inspired by UK designer flash-sale and outlet retailers, StoreHub organizes seasonal collections across Women, Men, Kids, Home & Furniture, and Beauty with clear brand discovery and category navigation.",
        ],
      },
      {
        heading: "Technology & Engineering",
        list: [
          "Backend: Python 3.12, Django 5.2 LTS, Django REST Framework, Simple JWT, and MySQL 8.0.",
          "Frontend: React, Vite, React Router, CSS Modules, and Vitest.",
          "Reliability: Concurrency-safe inventory locking, immutable order snapshots, and auditable stock movement ledgers.",
        ],
      },
    ],
  },
};

const SIDEBAR_LINKS = [
  { slug: "about", label: "About StoreHub" },
  { slug: "customer-services", label: "Customer Services" },
  { slug: "delivery", label: "Delivery Information" },
  { slug: "returns", label: "Returns & Refunds" },
  { slug: "terms", label: "Terms & Conditions" },
  { slug: "privacy", label: "Privacy & Cookies" },
];

export function InfoPage() {
  const { slug } = useParams();
  const page = CMS_PAGES[slug] || CMS_PAGES.about;

  return (
    <div className={styles.wrapper}>
      <aside className={`card ${styles.sidebar}`} aria-label="Information pages">
        <h2 style={{ marginTop: 0, fontSize: "1rem" }}>Help &amp; Information</h2>
        <ul className={styles.navList}>
          {SIDEBAR_LINKS.map((item) => {
            const isActive = (slug || "about") === item.slug;
            return (
              <li key={item.slug}>
                <Link
                  to={`/info/${item.slug}`}
                  className={`${styles.navLink} ${isActive ? styles.navLinkActive : ""}`}
                >
                  {item.label}
                </Link>
              </li>
            );
          })}
        </ul>
      </aside>

      <article className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.5rem" }}>
          <Link to="/">&larr; Back to Store</Link>
          <span style={{ fontSize: "0.82rem", color: "var(--muted)" }}>{page.updated}</span>
        </div>

        <h1 style={{ marginBottom: "0.25rem" }}>{page.title}</h1>
        <p className={styles.lead}>{page.lead}</p>

        {page.highlights && (
          <div className={styles.statsGrid}>
            {page.highlights.map((item) => (
              <div key={item.label} className={styles.statBox}>
                <div className={styles.statValue}>{item.value}</div>
                <div className={styles.statLabel}>{item.label}</div>
              </div>
            ))}
          </div>
        )}

        {page.table && (
          <div className={`${styles.section} table-wrap`}>
            <table>
              <thead>
                <tr>
                  {page.table.headers.map((h) => (
                    <th key={h}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {page.table.rows.map((row, idx) => (
                  <tr key={idx}>
                    {row.map((cell, cIdx) => (
                      <td key={cIdx}>{cell}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {page.sections?.map((sec) => (
          <section key={sec.heading} className={styles.section}>
            <h2>{sec.heading}</h2>
            {sec.paragraphs?.map((text, idx) => (
              <p key={idx} style={{ color: "var(--muted)" }}>
                {text}
              </p>
            ))}
            {sec.list && (
              <ul style={{ color: "var(--muted)", paddingLeft: "1.2rem", display: "grid", gap: "0.45rem" }}>
                {sec.list.map((li, idx) => (
                  <li key={idx}>{li}</li>
                ))}
              </ul>
            )}
          </section>
        ))}
      </article>
    </div>
  );
}
