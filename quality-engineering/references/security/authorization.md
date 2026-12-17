# Authorization and Access Control

## Purpose and Scope

Authorization determines **whether an authenticated (or anonymous) actor is permitted to perform a specific action on a specific resource**. Broken Access Control consistently ranks **#1** in both OWASP Top 10:2025 (`A01:2025`) and OWASP API Security Top 10 (`API1:2023 – Broken Object Level Authorization`).

Authentication proves *identity*; authorization enforces *boundaries*. Never assume an authenticated user is authorized for every endpoint or record they request.

---

## Access Control Models and Core Principles

### 1. Default-Deny and Server-Side Enforcement
- Every protected endpoint, background mutation, GraphQL resolver, and file download must enforce authorization **server-side** before accessing or mutating resources.
- Hiding UI buttons, disabling form controls, or filtering items only in client JavaScript provides **zero** security enforcement.
- Default-deny: Routes and operations must require explicit permission grants rather than relying on blocklists of "admin routes."

### 2. Core Authorization Dimensions
Evaluate access across three distinct questions:

1. **Function-Level Authorization (BFLA — `API5:2023`):** Can this role/actor invoke this endpoint or action at all? (e.g., regular user calling `POST /api/admin/users/promote` or `DELETE /api/tenants/{id}`).
2. **Object-Level Authorization / Resource Ownership (BOLA / IDOR — `API1:2023`):** Can this specific actor access or modify **this specific record**? (e.g., `/api/invoices/1042` belonging to another user or organization).
3. **Property-Level Authorization (BOPLA — `API3:2023`):** Which fields can this actor read or write on an object? (Prevents mass assignment of `role`, `isVerified`, `tenantId` on input, and excessive data exposure of internal/PII fields on output.)

### 3. RBAC, ABAC, and Multi-Tenant Isolation
- **RBAC (Role-Based Access Control):** Assigns permissions to roles (`viewer`, `editor`, `admin`). Works well for coarse function permissions, but **insufficient alone** when users can only access records they own or belong to.
- **ABAC (Attribute-Based Access Control):** Evaluates contextual attributes (resource owner, `tenantId`, document status, workspace membership, region).
- **Multi-Tenant Isolation:** In shared-infrastructure multi-tenant apps, **every query, cache key, file storage path, and background job** must bind tenant identity from the **verified session/token context**—never from a client-supplied `tenant_id` body/query field unless verified against the user's authorized memberships.

---

## How to Investigate Authorization in Existing Code

1. **Map roles, tenants, and sensitive resources:** Identify user roles, organization/tenant boundaries, and protected entities.
2. **Audit every route/resolver for middleware + object scoping:**
   - Does the route have auth middleware?
   - Does it enforce role/permission checks?
   - When loading a record by ID (`params.id`, `body.orderId`, `query.fileId`), is ownership or `tenantId` enforced *inside the database query* (`WHERE id = ? AND tenant_id = ?`) or immediately after fetch before acting?
3. **Check secondary/nested endpoints:** Developers often lock down `GET /orders/:id` and forget `POST /orders/:id/cancel`, `GET /orders/:id/invoice.pdf`, or `PATCH /comments/:id`.
4. **Check batch, search, and export endpoints:** Bulk endpoints (`POST /users/export`, `GET /search?orgId=...`) frequently bypass per-object checks applied to single-record endpoints.
5. **Inspect shared caches, object storage keys, and background jobs:** Verify cache lookups executed *before* DB queries use tenant-prefixed keys (`org:${orgId}:report:${id}` rather than `report:${id}`—otherwise a warm cache bypasses even a properly scoped DB query!), verify file/bucket keys isolate tenants, and ensure async jobs carry verified tenant context.

---

## Practical Example: IDOR / Cross-Tenant BOLA vs. Tenant-Scoped Query

### Flawed Implementation (Python / Django or SQLAlchemy-style)

```python
@require_auth
def download_invoice(request, invoice_id: int):
    # Checks user is logged in, but fetches by primary key globally!
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise Http404("Invoice not found")
    return serve_pdf(invoice.file_path)
```

**Why it is flawed:** Any authenticated user can iterate `invoice_id` (`1001, 1002, 1003...`) and download invoices belonging to other users or tenants (CWE-639 / OWASP API1:2023 BOLA).

### Improved Implementation

```python
@require_auth
def download_invoice(request, invoice_id: int):
    # Scope lookup directly to the authenticated actor's verified organization/ownership
    invoice = (
        db.query(Invoice)
        .filter(
            Invoice.id == invoice_id,
            Invoice.organization_id == request.user.organization_id,
        )
        .first()
    )
    if not invoice:
        raise Http404("Invoice not found")
    return serve_pdf(invoice.file_path)
```

*(If `request.user` can belong to multiple organizations and selects one via header/param, first verify membership in that `organization_id` server-side.)*

**Why it is appropriate:** Enforces tenant isolation directly at the data-access boundary and returns `404` without confirming whether the ID exists in another tenant.

**How to verify:** Write negative integration tests where Authenticated User B (Tenant 2) attempts to access, update, or download a resource created by User A (Tenant 1) and assert `403`/`404` rejection.

---

## Common False Positives

- **Reporting missing `tenant_id` checks on intentionally public catalog resources:** Public products, marketing pages, or shared reference lists do not require tenant scoping.
- **Flagging absence of per-route `if (user.orgId !== ...)` checks without inspecting middleware or ORM/RLS scopes:** Some apps enforce tenant context via route middleware, dependency-injected scoped repositories, or PostgreSQL Row-Level Security (RLS). Inspect the full request chain before reporting.
- **Confusing `404` vs. `403` on unauthorized object access:** Returning `404` for unauthorized object IDs is intentionally good practice when preventing resource-existence enumeration.

---

## Related References

- [authentication.md](./authentication.md) — Establishing verified identity before evaluating permissions.
- [api-security.md](./api-security.md) — Mass assignment, excessive data exposure, and API-level access boundaries.
- [security-foundations.md](./security-foundations.md) — Default-deny and trust boundary principles.
- [query-quality.md](../database/query-quality.md) — Tenant-safe query scoping across SQL and MongoDB/Mongoose helpers.
- [performance-engineering.md](../reliability-and-performance/performance-engineering.md) — Tenant-isolated cache key design and shared-cache hazards.
