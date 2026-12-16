import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { ErrorBanner, LoadingState } from "../components/StateViews";
import { useCart } from "../hooks/useCart";
import { cancelPayPalOrder, capturePayPalOrder } from "../services/orderService";

export function PayPalReturnPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { refreshCart } = useCart();

  const orderId = Number(searchParams.get("order_id") || "0");
  const token = searchParams.get("token") || "";
  const cancelled = searchParams.get("cancelled") === "1";

  const [statusMessage, setStatusMessage] = useState(
    cancelled ? "Cancelling unpaid PayPal order..." : "Capturing your PayPal payment..."
  );
  const [error, setError] = useState(null);
  const [cancelledDone, setCancelledDone] = useState(false);

  useEffect(() => {
    let active = true;
    if (!orderId) {
      setError("Missing order reference in PayPal return URL.");
      return;
    }

    if (cancelled) {
      cancelPayPalOrder(orderId)
        .then(async () => {
          await refreshCart();
          if (active) {
            setStatusMessage("PayPal payment was cancelled and reserved stock was restored.");
            setCancelledDone(true);
          }
        })
        .catch((err) => {
          if (active) setError(err);
        });
      return () => {
        active = false;
      };
    }

    if (!token) {
      setError("Missing PayPal approval token in return URL.");
      return;
    }

    capturePayPalOrder(orderId, token)
      .then(async (order) => {
        await refreshCart();
        if (active) {
          navigate(`/orders/${order.id}`, { replace: true });
        }
      })
      .catch((err) => {
        if (active) setError(err);
      });

    return () => {
      active = false;
    };
  }, [orderId, token, cancelled, navigate, refreshCart]);

  if (error) {
    return (
      <div className="card" style={{ maxWidth: "520px", margin: "2rem auto" }}>
        <h1 style={{ marginTop: 0 }}>PayPal Checkout</h1>
        <ErrorBanner error={error} />
        <Link to="/orders" className="btn btn-secondary">
          View Orders
        </Link>
      </div>
    );
  }

  if (cancelledDone) {
    return (
      <div className="card" style={{ maxWidth: "520px", margin: "2rem auto" }}>
        <h1 style={{ marginTop: 0 }}>Payment Cancelled</h1>
        <p>{statusMessage}</p>
        <Link to="/" className="btn">
          Return to Store
        </Link>
      </div>
    );
  }

  return <LoadingState message={statusMessage} />;
}
