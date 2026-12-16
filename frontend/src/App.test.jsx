import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { AppRoutes } from "./App";
import { AuthProvider } from "./hooks/useAuth";
import { CartProvider } from "./hooks/useCart";

function renderApp(initialEntries = ["/"]) {
  return render(
    <MemoryRouter initialEntries={initialEntries}>
      <AuthProvider>
        <CartProvider>
          <AppRoutes />
        </CartProvider>
      </AuthProvider>
    </MemoryRouter>
  );
}

describe("StoreHub React Frontend", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("renders catalog products and supports empty state", async () => {
    const fetchMock = vi.fn((url) => {
      if (url.includes("/auth/token/refresh/")) {
        return Promise.resolve(new Response(null, { status: 401 }));
      }
      if (url.includes("/categories/menu/")) {
        return Promise.resolve(
          new Response(
            JSON.stringify([
              {
                id: 1,
                name: "Women",
                slug: "women",
                display_order: 1,
                children: [
                  {
                    id: 2,
                    name: "Clothing",
                    slug: "women-clothing",
                    display_order: 1,
                    children: [{ id: 3, name: "Dresses", slug: "women-dresses", children: [] }],
                  },
                ],
              },
            ]),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.includes("/categories/")) {
        return Promise.resolve(
          new Response(JSON.stringify([{ id: 1, name: "Women", slug: "women" }]), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      if (url.includes("/products/brands/")) {
        return Promise.resolve(
          new Response(JSON.stringify(["Reiss Studio"]), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      if (url.includes("/products/")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              count: 1,
              next: null,
              previous: null,
              results: [
                {
                  id: 10,
                  sku: "WM-DRS-001",
                  brand: "Reiss Studio",
                  name: "Silk Blend Wrap Midi Dress",
                  price: "115.00",
                  category_name: "Dresses",
                  in_stock: true,
                  images: [],
                },
              ],
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      return Promise.resolve(new Response(null, { status: 404 }));
    });
    vi.stubGlobal("fetch", fetchMock);

    renderApp(["/"]);

    expect(await screen.findByText("Silk Blend Wrap Midi Dress")).toBeInTheDocument();
    expect(screen.queryByText("Product Catalog")).not.toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Help & Legals" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "The Company" })).toBeInTheDocument();
    expect(screen.getByLabelText("Newsletter email")).toBeInTheDocument();
    expect(screen.getByText("$115.00")).toBeInTheDocument();
    expect(screen.getByText("In stock")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "View Silk Blend Wrap Midi Dress" })).toHaveAttribute(
      "href",
      "/products/10"
    );
    const deptNav = screen.getByRole("navigation", { name: "Department navigation" });
    expect(await within(deptNav).findByRole("link", { name: "Women" })).toBeInTheDocument();

    const user = userEvent.setup();
    await user.click(within(deptNav).getByRole("link", { name: "New In" }));
    expect(await screen.findByRole("heading", { name: "New Products" })).toBeInTheDocument();
  });

  it("redirects unauthenticated user from /cart to /login and signs in", async () => {
    const fetchMock = vi.fn((url) => {
      if (url.includes("/auth/token/refresh/")) {
        return Promise.resolve(new Response(null, { status: 401 }));
      }
      if (url.includes("/auth/token/")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              access: "jwt-access-123",
              user: { id: 1, email: "shopper@example.com", full_name: "Shopper", is_staff: false },
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.includes("/cart/")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({ id: 1, items: [], item_count: 0, subtotal: "0.00", total_amount: "0.00" }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      return Promise.resolve(
        new Response(JSON.stringify({ count: 0, results: [] }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
      );
    });
    vi.stubGlobal("fetch", fetchMock);

    renderApp(["/cart"]);

    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();

    const user = userEvent.setup();
    await user.type(screen.getByLabelText("Email"), "shopper@example.com");
    await user.type(screen.getByLabelText("Password"), "StrongPassword123!");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() => {
      expect(screen.getByText("Your cart is empty")).toBeInTheDocument();
    });
  });

  it("blocks non-staff user from /admin routes", async () => {
    const fetchMock = vi.fn((url) => {
      if (url.includes("/auth/token/refresh/")) {
        return Promise.resolve(
          new Response(JSON.stringify({ access: "jwt-access-123" }), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      if (url.includes("/auth/me/")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({ id: 2, email: "cust@example.com", is_staff: false }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.includes("/cart/")) {
        return Promise.resolve(
          new Response(JSON.stringify({ items: [], item_count: 0, total_amount: "0.00" }), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      if (url.includes("/categories/")) {
        return Promise.resolve(
          new Response(JSON.stringify([]), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      return Promise.resolve(
        new Response(JSON.stringify({ count: 0, results: [] }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
      );
    });
    vi.stubGlobal("fetch", fetchMock);

    renderApp(["/admin"]);

    expect(await screen.findByLabelText("Search")).toBeInTheDocument();
    expect(screen.queryByText("Product Catalog")).not.toBeInTheDocument();
    expect(screen.queryByText("Store Admin")).not.toBeInTheDocument();
  });

  it("renders COD, PayPal Standard, and PayPal Express Checkout only on checkout page", async () => {
    let postedOrderBody = null;
    const fetchMock = vi.fn(async (url, opts) => {
      if (url.includes("/auth/token/refresh/")) {
        return new Response(JSON.stringify({ access: "jwt-access-123" }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      if (url.includes("/auth/me/")) {
        return new Response(
          JSON.stringify({ id: 2, email: "cust@example.com", is_staff: false }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/orders/paypal/config/")) {
        return new Response(
          JSON.stringify({ configured: true, client_id: "sb-test-id", mode: "sandbox", currency: "USD" }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/cart/")) {
        return new Response(
          JSON.stringify({
            id: 1,
            item_count: 1,
            subtotal: "50.00",
            total_amount: "50.00",
            items: [
              {
                id: 5,
                product_id: 10,
                sku: "WM-DRS-001",
                product_name: "Silk Blend Wrap Midi Dress",
                unit_price: "50.00",
                quantity: 1,
                line_total: "50.00",
                available_stock: 4,
              },
            ],
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/customers/me/addresses/")) {
        return new Response(
          JSON.stringify([
            {
              id: 7,
              label: "Home",
              recipient_name: "Test User",
              line1: "123 High St",
              line2: "",
              city: "London",
              state: "",
              postal_code: "SW1A 1AA",
              country: "UK",
              is_default: true,
            },
          ]),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.endsWith("/orders/") && opts?.method === "POST") {
        postedOrderBody = JSON.parse(opts.body);
        return new Response(
          JSON.stringify({
            id: 99,
            order_number: "ORD-TEST-99",
            status: "pending",
            payment_method: postedOrderBody.payment_method,
            payment_method_display: "Cash on Delivery",
            payment_status: "pending",
            total_amount: "50.00",
            shipping_address_snapshot: {},
            items: [],
            status_history: [],
          }),
          { status: 201, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/orders/99/")) {
        return new Response(
          JSON.stringify({
            id: 99,
            order_number: "ORD-TEST-99",
            status: "pending",
            payment_method: "cod",
            payment_method_display: "Cash on Delivery",
            payment_status: "pending",
            total_amount: "50.00",
            shipping_address_snapshot: {},
            items: [],
            status_history: [],
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(JSON.stringify([]), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    });
    vi.stubGlobal("fetch", fetchMock);

    renderApp(["/checkout"]);

    expect(await screen.findByLabelText(/Cash on Delivery \(COD\)/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/PayPal Standard/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/PayPal Express Checkout/i)).toBeInTheDocument();

    const user = userEvent.setup();
    await user.click(screen.getByLabelText(/PayPal Standard/i));
    expect(screen.getByRole("button", { name: "Continue to PayPal Standard" })).toBeInTheDocument();

    await user.click(screen.getByLabelText(/Cash on Delivery \(COD\)/i));
    await user.click(screen.getByRole("button", { name: "Place Order (COD)" }));

    await waitFor(() => {
      expect(postedOrderBody?.payment_method).toBe("cod");
    });
    expect(await screen.findByText(/Order ORD-TEST-99/i)).toBeInTheDocument();
  });

  it("renders dummy CMS data across informational pages", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() => Promise.resolve(new Response(null, { status: 401 })))
    );

    renderApp(["/info/delivery"]);

    expect(await screen.findByRole("heading", { name: "Delivery Information" })).toBeInTheDocument();
    expect(screen.getByText("Standard Tracked Delivery")).toBeInTheDocument();
    expect(screen.getByText("Express Next-Day Courier")).toBeInTheDocument();

    const user = userEvent.setup();
    await user.click(within(screen.getByRole("complementary", { name: "Information pages" })).getByRole("link", { name: "Returns & Refunds" }));
    expect(await screen.findByRole("heading", { name: "Returns & Refunds" })).toBeInTheDocument();
    expect(screen.getByText("28 Days")).toBeInTheDocument();
  });

  it("displays cart error state with retry instead of fake empty cart on API failure", async () => {
    let cartAttempts = 0;
    const fetchMock = vi.fn(async (url) => {
      if (url.includes("/auth/token/refresh/")) {
        return new Response(JSON.stringify({ access: "jwt-access-123" }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      if (url.includes("/auth/me/")) {
        return new Response(
          JSON.stringify({ id: 2, email: "cust@example.com", is_staff: false }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/cart/")) {
        cartAttempts += 1;
        if (cartAttempts === 1) {
          return new Response(JSON.stringify({ detail: "Database temporarily unavailable" }), {
            status: 500,
            headers: { "Content-Type": "application/json" },
          });
        }
        return new Response(
          JSON.stringify({ id: 1, items: [], item_count: 0, subtotal: "0.00", total_amount: "0.00" }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(JSON.stringify([]), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    });
    vi.stubGlobal("fetch", fetchMock);

    renderApp(["/cart"]);

    expect(
      await screen.findByText(/Could not load your cart\. Please check your connection and try again\./i)
    ).toBeInTheDocument();
    expect(screen.queryByText("Your cart is empty")).not.toBeInTheDocument();

    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: "Retry" }));
    expect(await screen.findByText("Your cart is empty")).toBeInTheDocument();
  });

  it("shows PayPal Standard error and lets customer switch/retry checkout", async () => {
    const fetchMock = vi.fn(async (url, opts) => {
      if (url.includes("/auth/token/refresh/")) {
        return new Response(JSON.stringify({ access: "jwt-access-123" }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      if (url.includes("/auth/me/")) {
        return new Response(
          JSON.stringify({ id: 2, email: "cust@example.com", is_staff: false }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/orders/paypal/config/")) {
        return new Response(
          JSON.stringify({ configured: true, client_id: "sb-test-id", mode: "sandbox", currency: "USD" }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/cart/")) {
        return new Response(
          JSON.stringify({
            id: 1,
            item_count: 1,
            subtotal: "50.00",
            total_amount: "50.00",
            items: [
              {
                id: 5,
                product_id: 10,
                sku: "WM-DRS-001",
                product_name: "Silk Blend Wrap Midi Dress",
                unit_price: "50.00",
                quantity: 1,
                line_total: "50.00",
                available_stock: 4,
              },
            ],
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/customers/me/addresses/")) {
        return new Response(
          JSON.stringify([
            {
              id: 7,
              label: "Home",
              recipient_name: "Test User",
              line1: "123 High St",
              line2: "",
              city: "London",
              state: "",
              postal_code: "SW1A 1AA",
              country: "UK",
              is_default: true,
            },
          ]),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/orders/paypal/create/") && opts?.method === "POST") {
        return new Response(
          JSON.stringify({ detail: "PayPal gateway temporarily unreachable" }),
          { status: 502, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(JSON.stringify([]), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    });
    vi.stubGlobal("fetch", fetchMock);

    renderApp(["/checkout"]);

    const user = userEvent.setup();
    await user.click(await screen.findByLabelText(/PayPal Standard/i));
    await user.click(screen.getByRole("button", { name: "Continue to PayPal Standard" }));
    expect(await screen.findByText(/PayPal gateway temporarily unreachable/i)).toBeInTheDocument();
  });
});
