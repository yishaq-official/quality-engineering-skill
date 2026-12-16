# API Design

## Purpose and Scope

API design governs the **clarity, predictability, compatibility, and operational safety of system contracts** between producers and consumers (REST/HTTP, GraphQL, or RPC).

This document covers contract modeling, schemas, pagination, error structures, versioning, and idempotency semantics. Authentication, authorization, rate limiting, mass assignment, and webhook signature security are handled in the API security domain.

---

## Core API Design Principles

### 1. Explicit, Consistent Contracts
- Request payloads, query parameters, path parameters, and response bodies should have explicit schemas and predictable field types (do not return a string `"123"` in one endpoint and integer `123` in another, or omit fields inconsistently vs. explicit `null`).
- Choose one style idiomatically and stay consistent:
  - **RESTful resources:** Nouns for resources (`/orders`, `/orders/{id}`), HTTP verbs for standard operations (`GET`, `POST`, `PUT`/`PATCH`, `DELETE`), and pragmatic action sub-resources (`/orders/{id}/cancel`) when state transitions do not map cleanly to `PATCH`.
  - **RPC / GraphQL:** Clear operation names, bounded query complexity/depth (for GraphQL), and explicit input/output types.

### 2. Accurate HTTP Semantics
- Use status codes accurately so clients and intermediaries (caches, retries, SDKs) behave predictably:
  - `200 OK` / `201 Created` (with `Location` or created representation) / `204 No Content`
  - `400 Bad Request` / `422 Unprocessable Entity` (validation/domain rejection)
  - `401 Unauthorized` (missing/invalid authentication) vs. `403 Forbidden` (authenticated but not permitted)
  - `404 Not Found` / `409 Conflict` (state/uniqueness conflict)
  - `429 Too Many Requests` / `500 Internal Server Error` / `503 Service Unavailable`
- Never return `200 OK` with `{ "success": false, "error": "..." }` for failed REST calls unless constrained by an established legacy protocol (such as GraphQL's `errors` envelope).

### 3. Bounded Collections and Pagination
Unbounded `GET /items` endpoints that return every row in a growing table create memory spikes, slow serialization, and client timeouts.

- **Offset pagination (`?page=2&limit=50`):** Simple and supports jumping to arbitrary pages, but suffers from drift (skipped/duplicated items when rows insert/delete) and degrades on deep offsets (`OFFSET 100000`).
- **Cursor/keyset pagination (`?cursor=...&limit=50`):** Stable under concurrent writes and fast at arbitrary depth, though it does not support arbitrary page jumping.
- Always enforce a **server-side maximum page size** (clamping or rejecting `?limit=1000000`).

### 4. Consistent, Safe Error Responses
- Return a predictable structured error body (e.g., following **RFC 9457 Problem Details** or a consistent `{ code, message, details, requestId }` contract) so clients can handle errors programmatically.
- Include correlation/request IDs for support diagnostics without exposing stack traces, SQL errors, file paths, or internal hostnames to callers.

### 5. Versioning and Backward Compatibility
- Prefer **additive, backward-compatible evolution** (adding optional fields, new endpoints) over frequent breaking versions.
- Breaking changes—renaming/removing fields, tightening validation on existing inputs, changing types or status codes—require a clear versioning or deprecation strategy (URI `/v1/`, header versioning, or versioned GraphQL fields with deprecation metadata).

### 6. Idempotency Semantics
State-changing operations vulnerable to network retries (payments, order creation, webhook ingestion) should define clear idempotency semantics:
- `GET`, `HEAD`, `PUT`, and `DELETE` should be naturally idempotent where applicable.
- Non-idempotent `POST` operations with financial or duplicate-creation impact should support client-supplied `Idempotency-Key` headers paired with server-side conflict/replay handling.

---

## How to Investigate API Quality in Existing Code

1. **Inspect route definitions and schemas together:** Check whether validation schemas match actual database/domain constraints (e.g., max string lengths, numeric ranges, allowed enums).
2. **Audit list endpoints:** Check for missing pagination, missing max-limit enforcement, or unbounded `include`/`expand` parameters.
3. **Trace error middleware:** Trigger or inspect validation, 404, 409, and unexpected 500 error handlers to confirm consistent shapes and absence of leaked internals.
4. **Check response serialization:** Verify APIs return explicit response DTOs/serializers rather than dumping raw ORM entities (which tightly couples DB schema to public API contracts and risks leaking internal fields).

---

## Practical Example: Unbounded List & Raw Error Leak vs. Bounded Contract

### Flawed Implementation (Python / FastAPI)

```python
@app.get("/api/orders")
def list_orders(db: Session = Depends(get_db)):
    try:
        return db.query(Order).all()
    except Exception as e:
        return {"ok": False, "error": str(e)}
```

**Why it is flawed:**
1. Returns all `Order` rows unbounded (`O(N)` memory and response size).
2. Serializes raw ORM `Order` models directly, coupling internal columns to external consumers.
3. Swallows exceptions into HTTP `200 OK` while leaking raw exception text (`str(e)`).

### Improved Implementation (Python / FastAPI)

```python
@app.get("/api/orders", response_model=PaginatedOrdersResponse)
def list_orders(
    limit: int = Query(default=25, ge=1, le=100),
    cursor: int | None = Query(default=None, ge=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, next_cursor = fetch_user_orders(db, user_id=current_user.id, limit=limit, cursor=cursor)
    return PaginatedOrdersResponse(items=items, next_cursor=next_cursor)
```

*(With global exception handlers mapping unexpected failures to RFC 9457 / structured `500` responses logged with a correlation ID.)*

**Why it is appropriate:** Enforces bounded keyset pagination (`1..100`), uses an explicit response schema (`PaginatedOrdersResponse`), scopes queries to the authenticated user, and delegates unexpected faults to centralized safe error handling.

**How to verify:** Test default pagination, boundary `limit=0` / `limit=101` rejection (`422`), cursor traversal without duplicates, and confirm unexpected server errors return `500` without raw exception strings.

---

## Common False Positives

- **Demanding URI `/v1/` versioning on an internal single-client BFF (Backend-for-Frontend):** If frontend and backend deploy together under one team, explicit versioning ceremony may be unnecessary until external or version-pinned mobile clients exist.
- **Critiquing action endpoints (`/invoices/{id}/send`) as "not pure REST":** Modeling domain state transitions as explicit action endpoints is often clearer and safer than overloading `PATCH /invoices/{id}` with implicit side effects.
- **Flagging offset pagination on small, low-churn admin tables:** Offset pagination is entirely acceptable for small datasets where deep-page performance and write drift are negligible.

---

## Related References

- [application-architecture.md](./application-architecture.md) — Partitioning transport from business rules.
- [backend-quality.md](./backend-quality.md) — Server-side request lifecycle and validation boundaries.
- [distributed-systems.md](./distributed-systems.md) — Timeouts, retries, and backward compatibility across services.
