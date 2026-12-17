# Unit and Integration Testing

## Purpose and Scope

Unit and integration tests form the **fast, diagnostic backbone** of software verification. Knowing where to draw the boundary between them—and when to use real dependencies versus test doubles—determines whether a test suite catches real production bugs or only validates its own mocks.

---

## 1. Unit Testing

**Scope:** Verifies an isolated function, class, or pure domain module in memory with zero external I/O (no network, disk DB, or real clock).

**Best applied to:**
- Business calculations (pricing, discounts, tax, quota math).
- Parsers, validators, formatters, and state-machine transitions.
- Edge-case-dense algorithms and domain policy predicates.

**Avoid unit-testing trivial wiring:** Writing unit tests for one-line getters/setters or mocking 6 repository dependencies just to assert `repo.save()` was called once adds maintenance friction with almost no defect detection.

---

## 2. Integration and API Testing

**Scope:** Verifies multiple layers working together across real boundaries—HTTP router + middleware + validation + business logic + **real test database** (e.g., ephemeral Postgres/Mongo container, isolated test schema, or SQLite when dialect-compatible).

**What integration tests catch that unit tests miss:**
- Broken SQL queries, missing indexes/constraints, N+1 errors, transaction rollbacks, and schema migration mismatches.
- Middleware ordering mistakes (e.g., route registered before auth or error handler).
- Serialization mismatches, status codes, content types, and validation schema drift.

**API testing discipline:** Exercise real HTTP endpoints (`supertest`, FastAPI `TestClient`/`httpx`, Go `httptest`), asserting status codes, response payloads, headers (`Set-Cookie`, `Cache-Control`), and persisted database side effects.

---

## 3. Mocking and Test Doubles Discipline

Use test doubles intentionally by boundary type:

| Dependency Type | Recommended Strategy | Why |
| :--- | :--- | :--- |
| **Pure in-process collaborators** | Use the real implementation | Faster, zero mock drift, verifies real interactions |
| **Owned database / cache** | Prefer a real ephemeral test instance in integration tests | Catches real query syntax, constraint, and concurrency bugs |
| **Third-party external APIs** (Stripe, SMTP, Twilio, OAuth) | Stub/fake at the client wrapper or HTTP mock boundary (`msw`, `respx`, `httptest.Server`) | Keeps tests fast, offline, deterministic, and avoids hitting external accounts |
| **System clock / UUID / RNG** | Inject controllable clock/ID provider when testing expiration or deterministic output | Avoids `sleep()` and flaky midnight/TTL boundaries |

**The Over-Mocking Trap:** When a test mocks the database client or ORM (`jest.spyOn(db, "query").mockResolvedValue(...)`), it proves only that your mock returned what you told it to return—it will happily pass even if the SQL syntax is invalid or tenant filtering (`WHERE org_id = ?`) was deleted!

---

## How to Investigate Unit and Integration Tests

1. **Inspect test imports and setup:** Are tests using real test DBs/fixtures or mocking internal repositories and ORMs everywhere?
2. **Check dialect parity:** If production runs PostgreSQL with `JSONB`, `ARRAY`, or `ON CONFLICT`, verify whether tests running against SQLite hide dialect-specific failures.
3. **Check API error and validation assertions:** Confirm API tests verify both `2xx` persistence *and* `400`/`401`/`403`/`404`/`409`/`422` failure contracts.
4. **Check external boundary fakes:** Verify tests never make live network calls to external third-party APIs during automated runs.

---

## Practical Example: Over-Mocked Unit Test vs. Real Boundary Integration Test

### Flawed Test (Over-Mocked ORM)

```typescript
test("getUserInvoices returns user invoices", async () => {
  const mockFindMany = vi.fn().mockResolvedValue([{ id: "inv_1", total: 500 }]);
  const fakeDb = { invoice: { findMany: mockFindMany } };

  const result = await getUserInvoices(fakeDb as any, "user_42");
  expect(result).toHaveLength(1);
});
```

**Why it is flawed:** Even if `getUserInvoices` omits `where: { userId }` (an IDOR vulnerability!) or breaks the Prisma query syntax, `mockFindMany` still resolves `[{ id: "inv_1", total: 500 }]` and the test passes.

### Improved Integration Test (Real Test Database)

```typescript
test("GET /api/invoices returns only the authenticated user's invoices", async () => {
  const alice = await createTestUser(db, { email: "alice@example.com" });
  const bob = await createTestUser(db, { email: "bob@example.com" });
  await createTestInvoice(db, { userId: alice.id, totalCents: 1500 });
  await createTestInvoice(db, { userId: bob.id, totalCents: 9900 });

  const res = await request(app)
    .get("/api/invoices")
    .set("Authorization", `Bearer ${signTestToken(alice)}`);

  expect(res.status).toBe(200);
  expect(res.body.items).toHaveLength(1);
  expect(res.body.items[0].totalCents).toBe(1500);
});
```

**Why it is appropriate:** Exercises auth middleware, routing, query filtering against real data from two distinct users, and response serialization—catching authorization leaks and query bugs immediately.

---

## Common False Positives

- **Flagging HTTP mocking (`nock`, `msw`, `responses`) for external Stripe/GitHub/email APIs:** Mocking *external third-party networks* is proper test isolation; only over-mocking *your own* database/internal logic is an anti-pattern.
- **Demanding unit tests for pure glue code already covered by fast API integration tests:** Avoid redundant tests that duplicate coverage without catching new failure modes.

---

## Related References

- [testing-fundamentals.md](./testing-fundamentals.md) — Choosing test levels and edge-case design.
- [test-quality-and-coverage.md](./test-quality-and-coverage.md) — Test isolation, DB cleanup, and deterministic clocks.
- [security-testing.md](./security-testing.md) — Dedicated authorization and negative security integration tests.
