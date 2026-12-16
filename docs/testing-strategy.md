# Testing Strategy

Testing is part of feature development, not a final activity. Add tests alongside every implemented model, service, endpoint, and React feature.

## Testing objectives

- Verify business rules and database integrity constraints.
- Confirm API contracts, status codes, and serializer validation.
- Enforce authentication, staff role boundaries, and customer object-level ownership.
- Protect concurrency-critical workflows (checkout, stock deduction, order cancellation).
- Catch regressions when modifying existing behaviour.

## Backend test layers (`pytest`, `pytest-django`, `factory-boy`)

### 1. Model tests

Test:

- Required fields, defaults, and string representations.
- Unique constraints (`User.email`, `Category.slug`, `Product.sku`, `Cart.user` `1:1`, `(user, idempotency_key)` on `Order`).
- Database `CheckConstraint`s enforced on MySQL 8.0+ (`Product.price >= 0`, `InventoryRecord.quantity_on_hand >= 0`, `CartItem.quantity >= 1`).
- Foreign-key deletion rules (`PROTECT` / `SET_NULL` / `CASCADE`) and decimal precision.

### 2. Service / business-logic tests

Test service functions directly:

- Product visibility rules (active product + active category).
- Inventory adjustments and immutable `StockMovement` creation.
- Cart quantity validation and server-side price/total calculation.
- Order status transition rules and stock restoration on cancellation.
- Rejection of checkout when cart is empty, product is inactive, or stock is insufficient.

### 3. API tests

Test every endpoint for:

- Expected HTTP status codes and JSON response shapes.
- Invalid payloads and boundary validation (`400 Bad Request`).
- Unauthenticated access (`401 Unauthorized`).
- Staff-only endpoints accessed by regular customers (`403 Forbidden`).
- Cross-customer resource access (`404 Not Found` for another customer's cart, address, or order).
- Pagination, search, filtering, and whitelisted ordering.

### 4. Workflow & concurrency tests

Prioritize end-to-end backend workflows:

- Create category and product -> restock inventory -> verify `StockMovement` history.
- Register customer -> add delivery address -> add to cart -> update quantity -> place order.
- Verify transaction rollback: failed checkout (e.g., one out-of-stock item) leaves stock, cart, and orders unchanged.
- Verify idempotency: repeating `POST /api/v1/orders/` with the same `idempotency_key` returns `200 OK` with the original order without deducting stock twice.
- Verify PayPal failure compensation: if PayPal order creation fails, the pending order is cancelled (`payment_status="failed"`) and stock is restored.
- Verify concurrency safety on **MySQL 8.0 InnoDB** (not SQLite, because SQLite does not exercise `SELECT ... FOR UPDATE` row locking): two competing checkout calls for the last available unit result in one success and one `InsufficientStockError`, with `quantity_on_hand == 0`.

## Frontend test areas (`Vitest`, `React Testing Library`)

For React pages and features under `frontend/src/`:

- Rendering and accessibility of key pages (catalog, product detail, cart, checkout, admin views).
- Form validation messages and server error display.
- Explicit loading, empty, success, and error UI states.
- Auth context & route guards (redirecting unauthenticated or non-staff users).
- API service layer behaviour (including token refresh retry on `401`).

## Test data

- Use `factory-boy` factories and pytest fixtures for repeatable synthetic data.
- Never use real customer names, emails, addresses, or payment details.
- Keep tests isolated and order-independent.

## Running tests

From `backend/`:

```bash
pytest
coverage run -m pytest
coverage report --fail-under=80
```

From `frontend/`:

```bash
npm test
npm run lint
```

Do not chase a coverage number with trivial assertions; focus coverage on business rules, permissions, and failure paths.

## Definition of done

A feature is complete only when:

- Expected behaviour is implemented and follows [API Guidelines](api-guidelines.md).
- Input validation and backend permission checks are enforced.
- Model, service, API, or frontend tests pass locally (and in CI).
- Important failure and edge cases are covered.
- OpenAPI schema and relevant `docs/` files are updated.
- No secrets or real personal data are present in the repository.
