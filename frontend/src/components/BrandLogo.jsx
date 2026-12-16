export function BrandLogo() {
  return (
    <span style={{ display: "inline-flex", alignItems: "center", gap: "0.6rem" }}>
      <svg
        width="34"
        height="34"
        viewBox="0 0 64 64"
        fill="none"
        aria-hidden="true"
      >
        <rect width="64" height="64" rx="14" fill="#111827" />
        <path
          d="M22 24V20C22 14.477 26.477 10 32 10C37.523 10 42 14.477 42 20V24"
          stroke="#60A5FA"
          strokeWidth="3.5"
          strokeLinecap="round"
        />
        <path
          d="M15 24H49L52 50C52.2 51.657 50.907 53 49.238 53H14.762C13.093 53 11.8 51.657 12 50L15 24Z"
          fill="#FFFFFF"
        />
        <path
          d="M27.5 34.5C27.5 32.567 29.4 31.2 32 31.2C34.4 31.2 36.2 32.3 36.4 34M27.6 42.5C27.8 44.3 29.6 45.4 32 45.4C34.6 45.4 36.5 44.1 36.5 42.1C36.5 39.8 34.2 39 32 38.4C29.8 37.8 27.5 37 27.5 34.5"
          stroke="#1D4ED8"
          strokeWidth="3"
          strokeLinecap="round"
        />
      </svg>
      <span style={{ display: "flex", flexDirection: "column", lineHeight: 1.05 }}>
        <span style={{ fontSize: "1.15rem", fontWeight: 800, letterSpacing: "0.06em" }}>
          STOREHUB
        </span>
        <span
          style={{
            fontSize: "0.62rem",
            fontWeight: 600,
            letterSpacing: "0.18em",
            color: "#5a657a",
          }}
        >
          DESIGNER OUTLET
        </span>
      </span>
    </span>
  );
}
