# Testing Fundamentals

## Purpose and Scope

Testing provides **repeatable, automated evidence that software behaves correctly under normal, boundary, and failure conditions**, and enables safe changes without silent regressions.

A quality engineer evaluates testing by **risk coverage and behavioral evidence**—never by arbitrary test counts, rigid pyramid ratios, or blanket demands for 100% code coverage.

---

## The Testing Pyramid and Risk-Proportional Mix

Different testing layers prove fundamentally different properties:

| Level | Primary Purpose | Speed & Cost | What It Cannot Prove Alone |
| :--- | :--- | :--- | :--- |
| **Unit Tests** | Verify pure business rules, edge cases, state transitions, parsers | Very fast, cheap | Wiring, SQL/schema behavior, HTTP serialization, middleware |
| **Integration Tests** | Verify real boundaries (API handlers, auth middleware, DB queries, constraints, migrations) | Moderate | Full browser DOM/JS interactions, real third-party outages |
| **End-to-End (E2E) Tests** | Verify critical user journeys across UI + API + persistence | Slower, higher maintenance | Exhaustive branch/edge-case permutations efficiently |

**Context-aware mix:**
- Domain-heavy logic (pricing engines, compilers, permissions evaluators, parsers) thrives on dense **unit tests** + targeted integration tests.
- CRUD/API-centric backends often gain far higher confidence from **integration tests** against a real test database than from unit tests that mock out the ORM and database.
- Static marketing pages or tiny internal scripts do not need heavy E2E browser suites; high-risk auth, billing, and multi-tenant workflows do.

---

## Essential Testing Dimensions Beyond the Happy Path

Code rarely fails only on clean inputs. Always verify whether tests cover:

1. **Boundary Testing:** Minimum/maximum values (`0`, `-1`, `1`, max string length, page size `limit=0` / `limit=101`, empty lists, leap-year/timezone cutoffs).
2. **Negative Testing:** Rejected inputs, missing auth, unauthorized actors, expired tokens, malformed JSON, invalid state transitions (e.g., cancelling an already refunded order).
3. **Edge-Case and Concurrency Testing:** Duplicate submissions/idempotency keys, null/unicode characters, empty files, concurrent updates to scarce inventory/balances.
4. **Error-Path Testing:** Downstream timeouts, DB constraint violations, and verifying the system fails safely without leaking internals or corrupting state.

---

## Continuous Testing and Feedback Loops

Fast tests (unit + fast integration) belong in every developer run and PR check so defects surface immediately. Slower browser E2E or heavy load/security suites belong in merge/release pipelines proportional to team size and deployment cadence.

---

## How to Investigate Testing in a Codebase

1. **Discover existing test infrastructure:** Check `package.json`, `pyproject.toml`, `go.mod`, `pytest.ini`, `vitest.config.*`, `playwright.config.*`, and CI workflows (`.github/workflows/*`).
2. **Map critical risk areas to test coverage:** Ask *which workflows would hurt most if broken* (auth, authorization, payments, data migrations, core state machines) and inspect the tests protecting them.
3. **Check what is actually tested vs. mocked:** Read the test bodies—do tests run real assertions against meaningful scenarios, or only trivial smoke checks?
4. **Keep recommendations proportional:** Do not demand enterprise Playwright grids or mutation testing for a small prototype; focus missing test recommendations on the highest-risk untested paths.

---

## Practical Example: Happy-Path Only vs. Boundary & Negative Coverage

### Flawed Test Suite (Happy Path Only)

```python
def test_create_order():
    res = client.post("/orders", json={"item_id": 1, "qty": 2}, headers=auth_headers)
    assert res.status_code == 201
```

**Why it is flawed:** Only proves one valid case returns `201`. Leaves unauthenticated requests, negative/zero `qty`, out-of-stock behavior, missing `item_id`, and actual persisted order total completely unverified.

### Improved Test Suite (Behavioral + Boundary + Negative)

```python
def test_create_order_persists_server_total(client, user_headers, seed_item):
    res = client.post("/orders", json={"item_id": seed_item.id, "qty": 2}, headers=user_headers)
    assert res.status_code == 201
    assert res.json()["total_cents"] == 2 * seed_item.price_cents

@pytest.mark.parametrize("bad_qty", [0, -1, 100000])
def test_create_order_rejects_invalid_quantity(client, user_headers, seed_item, bad_qty):
    res = client.post("/orders", json={"item_id": seed_item.id, "qty": bad_qty}, headers=user_headers)
    assert res.status_code == 422

def test_create_order_requires_authentication(client, seed_item):
    res = client.post("/orders", json={"item_id": seed_item.id, "qty": 1})
    assert res.status_code == 401
```

**Why it is appropriate:** Verifies authoritative server-side pricing, enforces boundary quantities, and checks authentication at minimal runtime cost.

---

## Common False Positives

- **Flagging low unit-test counts when strong API/integration tests thoroughly cover the module:** Integration tests exercising real handlers and a test DB often give stronger evidence than mock-heavy unit tests.
- **Demanding E2E browser tests for backend-only libraries or CLI tools:** Match test layers to the application's actual interfaces.
- **Demanding 100% coverage percentages:** Coverage metrics measure executed lines, not assertion quality or missed edge cases (see [test-quality-and-coverage.md](./test-quality-and-coverage.md)).

---

## Related References

- [unit-and-integration-testing.md](./unit-and-integration-testing.md) — Boundary selection and mocking discipline.
- [end-to-end-and-regression-testing.md](./end-to-end-and-regression-testing.md) — Critical journey and regression protection.
- [security-testing.md](./security-testing.md) — Testing authentication, authorization, and abuse vectors.
- [test-quality-and-coverage.md](./test-quality-and-coverage.md) — Isolation, determinism, data management, and coverage interpretation.
