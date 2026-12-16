export function LoadingState({ message = "Loading..." }) {
  return (
    <div className="card" role="status" aria-live="polite">
      {message}
    </div>
  );
}

export function ErrorBanner({ error }) {
  if (!error) return null;
  const message = typeof error === "string" ? error : error.message || "Something went wrong.";
  return (
    <div className="alert alert-error" role="alert">
      {message}
    </div>
  );
}

export function EmptyState({ title, description, action }) {
  return (
    <div className="card">
      <h3 style={{ marginTop: 0 }}>{title}</h3>
      {description && <p style={{ color: "var(--muted)" }}>{description}</p>}
      {action}
    </div>
  );
}
