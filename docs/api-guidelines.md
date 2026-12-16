# API Guidelines

These guidelines define the contract for the Django REST Framework API. Keep this document synchronized with OpenAPI schemas and endpoint implementations.

## Base URL and versioning

All application endpoints live under a versioned prefix:

```text
/api/v1/
```

Keep API paths resource-oriented and use plural nouns for collections:

- Storefront & customer resources: `/api/v1/categories/`, `/api/v1/products/`, `/api/v1/customers/`, `/api/v1/cart/`, `/api/v1/orders/`
- Staff / administrative resources: `/api/v1/admin/categories/`, `/api/v1/admin/products/`, `/api/v1/admin/inventory/`, `/api/v1/admin/customers/`, `/api/v1/admin/orders/`, `/api/v1/admin/reports/`
- Auth & operations: `/api/v1/auth/`, `/api/v1/health/`

## HTTP methods

| Method | Intended use |
|---|---|
| `GET` | Retrieve a resource or collection |
| `POST` | Create a resource or trigger a clearly defined operation (e.g., checkout, stock adjustment) |
| `PUT` | Replace a resource representation |
| `PATCH` | Partially update a resource |
| `DELETE` | Delete a resource where deletion is allowed |

Never use `GET` for operations that modify state.

## Status codes

| Status | Meaning |
|---|---|
| `200 OK` | Request succeeded |
| `201 Created` | Resource created |
| `204 No Content` | Request succeeded with no response body |
| `400 Bad Request` | Validation or malformed payload error |
| `401 Unauthorized` | Authentication is missing, expired, or invalid |
| `403 Forbidden` | Authenticated user lacks required role/permission |
| `404 Not Found` | Resource does not exist or is not accessible to the requesting customer |
| `409 Conflict` | Request conflicts with current resource state (e.g., insufficient stock or invalid order status transition) |
| `500 Internal Server Error` | Unexpected server-side failure |

Return `404 Not Found` when a customer requests another customer's owned resource by ID (to avoid leaking resource existence), and `403 Forbidden` when a non-staff user calls a staff-only endpoint. Never expose stack traces, secrets, SQL details, or internal exception messages.

## Request and response conventions

- Use JSON for request and response bodies (`multipart/form-data` only for product image uploads).
- Use `snake_case` field names across JSON payloads and query parameters.
- Format decimal monetary values consistently as fixed-scale decimal strings (DRF default `DecimalField`, e.g., `"49.99"`).
- Never trust totals, prices, discounts, or stock quantities supplied by the client.
- Support `Idempotency-Key` header (or `idempotency_key` payload field) on `POST /api/v1/orders/` so retried checkout requests do not create duplicate orders.

### Error & success response examples

**Success (`201 Created` — `POST /api/v1/orders/`):**
```json
{
  "id": 42,
  "order_number": "ORD-20261216-9A4B2C10",
  "customer_email": "demo.customer@example.com",
  "status": "pending",
  "payment_method": "cod",
  "payment_method_display": "Cash on Delivery",
  "payment_status": "pending",
  "subtotal": "115.00",
  "total_amount": "115.00",
  "items": [
    {
      "id": 101,
      "product_id": 15,
      "sku_snapshot": "WM-DRS-001",
      "name_snapshot": "Silk Blend Wrap Midi Dress",
      "unit_price": "115.00",
      "quantity": 1,
      "line_total": "115.00"
    }
  ]
}
```

**Validation error (`400 Bad Request`):**
```json
{
  "quantity": ["Ensure this value is greater than or equal to 1."]
}
```

**Authentication failure (`401 Unauthorized`):**
```json
{
  "detail": "Authentication credentials were not provided."
}
```

**Permission failure (`403 Forbidden` — customer calling `/api/v1/admin/*`):**
```json
{
  "detail": "You do not have permission to perform this action."
}
```

**Cross-customer ownership check (`404 Not Found` — customer requesting another customer's order ID):**
```json
{
  "detail": "No Order matches the given query."
}
```

**Conflict / domain state error (`409 Conflict` — insufficient stock or invalid status transition):**
```json
{
  "detail": "Insufficient stock for SKU WM-BOT-004: requested 5, available 3."
}
```

**Idempotency-Key checkout behaviour (`POST /api/v1/orders/`):**
- First request with `Idempotency-Key: chk-uuid-1`: deducts stock, creates order, returns `201 Created`.
- Duplicate retry with the same `Idempotency-Key: chk-uuid-1`: skips stock deduction and returns the existing order with `200 OK`.

## Authentication and authorization

- Protect all customer and staff endpoints explicitly with DRF permission classes.
- Enforce object-level ownership (`request.user == obj.user`) for profiles, addresses, carts, and orders.
- Never rely on frontend route guards or hidden UI controls as authorization.
- Never return password hashes, refresh tokens in JSON responses, or unnecessary personal data.

### JWT token lifecycle (`/api/v1/auth/`)

- `POST /api/v1/auth/token/`: validates credentials, returns short-lived `access` token (e.g., 15 min) in the JSON body, and sets an `HttpOnly`, `SameSite=Lax` (`Secure` in production) refresh cookie.
- `POST /api/v1/auth/token/refresh/`: reads the `HttpOnly` refresh cookie, rotates and blacklists the previous refresh token, sets the new refresh cookie, and returns a fresh `access` token.
- `POST /api/v1/auth/logout/`: blacklists the refresh token and clears the refresh cookie.
- `GET /api/v1/auth/me/`: returns authenticated user ID, email, profile summary, and role flags (`is_staff`).

## Pagination, filtering, and search

- Apply `PageNumberPagination` to collection endpoints (default `page_size=20`, configurable via `?page_size=` up to a maximum cap of `100`).
- Standard paginated envelope:

```json
{
  "count": 42,
  "next": "http://127.0.0.1:8000/api/v1/products/?page=2",
  "previous": null,
  "results": []
}
```

- Whitelist filterable, searchable, and orderable fields explicitly using `django-filter` and DRF `SearchFilter` / `OrderingFilter`.

Example queries:

```text
/api/v1/products/?search=dress&category=women&ordering=price&page=1&page_size=20
/api/v1/products/?brand=Reiss%20Studio
```

## Domain business rules

### Product catalogue

- Public endpoints expose only products where `is_active=True` and parent `category.is_active=True`.
- Product `sku` and `slug` uniqueness must be enforced at the database level.
- Validate uploaded product images (allowed types such as JPEG/PNG/WebP and maximum size).

### Cart and checkout

- Recalculate all item subtotals and cart totals on the backend from live product prices.
- Validate product active status and `InventoryRecord.quantity_on_hand` when adding/updating cart items and again inside `transaction.atomic()` with `select_for_update()` at checkout.
- Prevent any customer from viewing or modifying another customer's cart.

### Orders

- Snapshot `sku_snapshot`, `name_snapshot`, `unit_price`, and `quantity` on `OrderItem` plus `shipping_address_snapshot` on `Order`.
- Enforce the allowed order-status transition map on the backend (`pending -> confirmed -> processing -> shipped -> delivered`; pre-shipment states may transition to `cancelled`).
- Record every status change in `OrderStatusHistory` with `changed_by` and timestamp.

## API documentation

Generate the OpenAPI 3 schema using `drf-spectacular`:

- Schema endpoint: `/api/schema/`
- Interactive Swagger UI: `/api/docs/`

Keep serializer fields, `@extend_schema` annotations, permission docs, and examples up to date as endpoints are added.

## Endpoint checklist

For each endpoint implemented, verify and document:

- Purpose and HTTP method
- Authentication requirement and required role/object permission
- Path and query parameters
- Request and success response schemas
- Validation and conflict/permission error responses
- Automated API tests covering success, validation failure, unauthorized (`401`), and forbidden/not-found (`403`/`404`) paths
