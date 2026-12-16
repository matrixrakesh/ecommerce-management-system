import { useEffect, useState } from "react";
import { ErrorBanner, LoadingState } from "../components/StateViews";
import {
  createAddress,
  deleteAddress,
  getAddresses,
  getProfile,
  updateAddress,
  updateProfile,
} from "../services/customerService";

export function AccountPage() {
  const [profile, setProfile] = useState({ email: "", full_name: "", phone: "" });
  const [addresses, setAddresses] = useState([]);
  const [newAddress, setNewAddress] = useState({
    label: "",
    recipient_name: "",
    line1: "",
    line2: "",
    city: "",
    state: "",
    postal_code: "",
    country: "USA",
    is_default: false,
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [message, setMessage] = useState("");

  async function loadAll() {
    setLoading(true);
    setError(null);
    try {
      const [prof, addrList] = await Promise.all([getProfile(), getAddresses()]);
      setProfile(prof);
      setAddresses(addrList);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadAll();
  }, []);

  async function handleProfileSave(e) {
    e.preventDefault();
    setError(null);
    setMessage("");
    try {
      const updated = await updateProfile({
        full_name: profile.full_name,
        phone: profile.phone,
      });
      setProfile(updated);
      setMessage("Profile saved.");
    } catch (err) {
      setError(err);
    }
  }

  async function handleAddAddress(e) {
    e.preventDefault();
    setError(null);
    setMessage("");
    try {
      await createAddress(newAddress);
      setNewAddress({
        label: "",
        recipient_name: "",
        line1: "",
        line2: "",
        city: "",
        state: "",
        postal_code: "",
        country: "USA",
        is_default: false,
      });
      setMessage("Address added.");
      await loadAll();
    } catch (err) {
      setError(err);
    }
  }

  async function handleSetDefault(id) {
    setError(null);
    try {
      await updateAddress(id, { is_default: true });
      await loadAll();
    } catch (err) {
      setError(err);
    }
  }

  async function handleDeleteAddress(id) {
    setError(null);
    try {
      await deleteAddress(id);
      await loadAll();
    } catch (err) {
      setError(err);
    }
  }

  if (loading) return <LoadingState message="Loading account..." />;

  return (
    <div style={{ display: "grid", gap: "1.25rem" }}>
      <h1 style={{ margin: 0 }}>Account & Addresses</h1>
      <ErrorBanner error={error} />
      {message && <div className="alert alert-success">{message}</div>}

      <div className="card">
        <h2 style={{ marginTop: 0 }}>Profile</h2>
        <form onSubmit={handleProfileSave}>
          <div className="field">
            <label htmlFor="acc-email">Email</label>
            <input id="acc-email" value={profile.email} disabled />
          </div>
          <div className="field">
            <label htmlFor="acc-name">Full name</label>
            <input
              id="acc-name"
              value={profile.full_name}
              onChange={(e) => setProfile({ ...profile, full_name: e.target.value })}
            />
          </div>
          <div className="field">
            <label htmlFor="acc-phone">Phone</label>
            <input
              id="acc-phone"
              value={profile.phone}
              onChange={(e) => setProfile({ ...profile, phone: e.target.value })}
            />
          </div>
          <button type="submit" className="btn">
            Save Profile
          </button>
        </form>
      </div>

      <div className="card">
        <h2 style={{ marginTop: 0 }}>Saved Addresses</h2>
        {addresses.length === 0 ? (
          <p style={{ color: "var(--muted)" }}>No addresses saved yet.</p>
        ) : (
          <div style={{ display: "grid", gap: "0.75rem", marginBottom: "1.25rem" }}>
            {addresses.map((addr) => (
              <div
                key={addr.id}
                className="card"
                style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "1rem", flexWrap: "wrap" }}
              >
                <div>
                  <strong>{addr.label || "Address"}</strong> {addr.is_default && "(Default)"}
                  <div>{addr.recipient_name}</div>
                  <div style={{ color: "var(--muted)", fontSize: "0.9rem" }}>
                    {addr.line1} {addr.line2}, {addr.city} {addr.state} {addr.postal_code}, {addr.country}
                  </div>
                </div>
                <div style={{ display: "flex", gap: "0.5rem" }}>
                  {!addr.is_default && (
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={() => handleSetDefault(addr.id)}
                    >
                      Set Default
                    </button>
                  )}
                  <button
                    type="button"
                    className="btn btn-danger"
                    onClick={() => handleDeleteAddress(addr.id)}
                  >
                    Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

        <h3>Add Address</h3>
        <form onSubmit={handleAddAddress}>
          <div className="field">
            <label htmlFor="addr-label">Label (e.g., Home, Work)</label>
            <input
              id="addr-label"
              value={newAddress.label}
              onChange={(e) => setNewAddress({ ...newAddress, label: e.target.value })}
            />
          </div>
          <div className="field">
            <label htmlFor="addr-rec">Recipient Name</label>
            <input
              id="addr-rec"
              required
              value={newAddress.recipient_name}
              onChange={(e) => setNewAddress({ ...newAddress, recipient_name: e.target.value })}
            />
          </div>
          <div className="field">
            <label htmlFor="addr-line1">Address Line 1</label>
            <input
              id="addr-line1"
              required
              value={newAddress.line1}
              onChange={(e) => setNewAddress({ ...newAddress, line1: e.target.value })}
            />
          </div>
          <div className="field">
            <label htmlFor="addr-city">City</label>
            <input
              id="addr-city"
              required
              value={newAddress.city}
              onChange={(e) => setNewAddress({ ...newAddress, city: e.target.value })}
            />
          </div>
          <div className="field">
            <label htmlFor="addr-postal">Postal Code</label>
            <input
              id="addr-postal"
              required
              value={newAddress.postal_code}
              onChange={(e) => setNewAddress({ ...newAddress, postal_code: e.target.value })}
            />
          </div>
          <div className="field">
            <label htmlFor="addr-country">Country</label>
            <input
              id="addr-country"
              required
              value={newAddress.country}
              onChange={(e) => setNewAddress({ ...newAddress, country: e.target.value })}
            />
          </div>
          <button type="submit" className="btn">
            Add Address
          </button>
        </form>
      </div>
    </div>
  );
}
