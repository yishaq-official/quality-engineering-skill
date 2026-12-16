# Test Quality and Coverage

## Purpose and Scope

A large test suite that is **flaky, order-dependent, brittle, or asserts trivial smoke checks** provides false confidence while slowing engineering velocity. Conversely, a focused suite with strong assertions, clean isolation, and deterministic execution provides reliable evidence of correctness.

**Core rule:** Never require 100% code coverage. Evaluate whether tests provide **meaningful evidence of critical behavior**, not how high a coverage percentage reads.

---

## What Makes a Test Suite Trustworthy

### 1. Meaningful Assertions (Behavior Over Execution)
Line coverage only proves a line *ran*—not that its output, side effects, or invariants were checked:
- **Weak ("smoke") assertion:** `expect(res.status).toBe(200)` or `expect(result).toBeDefined()` without checking calculated values, database persistence, or state transitions.
- **Strong assertion:** Verifies the exact domain outcome, persisted record state, error code, and absence of unintended side effects.

### 2. Test Isolation and Test Data Management
Tests must pass regardless of execution order, concurrency, or repetition:
- **Zero shared mutable state:** Never rely on `test_1_create_user` running before `test_2_delete_user`, or share static global DB rows across parallel tests that mutate them.
- **Clean database state per test:** Use per-test rolled-back transactions, fast table truncation between tests, or unique per-test entities/factories (`createUser()`) so tests remain self-contained.
- **Readable minimal fixtures:** Avoid 500-line shared global `seed.json` files where changing one user's role silently breaks 30 unrelated tests. Build local factories that specify only the attributes relevant to that test.

### 3. Deterministic Execution
Flaky tests erode team trust until developers ignore failures:
- Eliminate wall-clock sensitivity (`new Date()` vs. injected/mocked clock around expiration/midnight tests).
- Never hit live external internet APIs from unit/integration tests.
- Avoid `setTimeout`/`sleep` synchronization—await explicit promises, DB completion, or UI assertions.
- Watch for non-deterministic iteration order (hash maps, unsorted SQL queries without `ORDER BY`) when asserting array equality.

### 4. Test Maintainability (Testing Contracts, Not Internals)
Tests coupled to private helper calls, exact SQL string formatting, or internal component state break on every benign refactor. Assert public inputs/outputs, API contracts, and observable state changes so refactoring internal structure keeps tests green.

---

## Interpreting Code Coverage Honestly

- **What coverage tells you:** *Unreached* code (0% paths, dead branches, untested `catch` blocks) was definitely not verified. That is a useful diagnostic signal.
- **What coverage does NOT tell you:** Whether boundary conditions, race conditions, authorization denials, or assertions were actually checked on the lines that *did* execute.
- **Why 100% coverage is an anti-pattern:** Chasing 100% forces pointless tests on trivial boilerplate, unreachable defensive branches, and framework wiring—inflating maintenance cost without reducing real risk. Aim high on **critical domain, security, and error paths** instead.

---

## How to Investigate Test Quality

1. **Inspect test assertions:** Read 5–10 representative tests in critical modules. Do they check meaningful outcomes and error cases, or only `200 OK` / `toHaveBeenCalled()`?
2. **Check setup/teardown and factories:** Look for shared global IDs, missing cleanup between tests, or `sleep()` calls.
3. **Check determinism:** Look for unseeded `Math.random()`, current-date assumptions (`"2026-..."`), or live external URLs in tests.
4. **Look for skipped/disabled tests:** Numerous `.skip` / `@pytest.mark.skip` tests around core features often signal unresolved flakiness or broken invariants.

---

## Practical Example: Weak Shared-State Test vs. Isolated Strong Test

### Flawed Test (Order-Dependent + Weak Assertion)

```javascript
let createdId;

test("creates item", async () => {
  const res = await api.post("/items", { name: "Widget", price: 100 });
  createdId = res.body.id; // global state shared across tests!
  expect(res.status).toBe(201); // doesn't check persisted fields or invalid cases
});

test("deletes item", async () => {
  const res = await api.delete(`/items/${createdId}`); // crashes if run standalone!
  expect(res.status).toBe(204);
});
```

**Why it is flawed:** Running `"deletes item"` alone or in reverse/parallel fails because `createdId` is `undefined`; `"creates item"` never verifies persisted name/price.

### Improved Tests (Self-Contained + Behavioral Verification)

```javascript
test("creates item with validated attributes", async () => {
  const res = await api.post("/items", { name: "Widget", priceCents: 100 });
  expect(res.status).toBe(201);
  expect(res.body).toMatchObject({ name: "Widget", priceCents: 100 });

  const fetched = await api.get(`/items/${res.body.id}`);
  expect(fetched.status).toBe(200);
  expect(fetched.body.name).toBe("Widget");
});

test("deletes an existing item and returns 404 thereafter", async () => {
  const item = await createTestItem({ name: "Temp", priceCents: 50 });
  const del = await api.delete(`/items/${item.id}`);
  expect(del.status).toBe(204);

  const after = await api.get(`/items/${item.id}`);
  expect(after.status).toBe(404);
});
```

**Why it is appropriate:** Each test creates its own isolated prerequisite data, verifies actual persisted behavior and post-delete state (`404`), and runs reliably in any order or in parallel.

---

## Common False Positives

- **Flagging a project with 75–85% coverage as "under-tested" purely from the percentage:** Inspect *what* is uncovered—missing coverage on generated DTOs or CLI arg parsing is benign; missing coverage on auth checks or billing math is critical.
- **Complaining about modest duplication inside test cases (DAMP over DRY):** Clear, self-contained test setup inside each test is often far easier to read and debug than deeply nested shared `beforeEach` helper abstractions.

---

## Related References

- [testing-fundamentals.md](./testing-fundamentals.md) — Pyramid proportionality and boundary/negative test selection.
- [unit-and-integration-testing.md](./unit-and-integration-testing.md) — Real boundaries vs. over-mocking.
- [end-to-end-and-regression-testing.md](./end-to-end-and-regression-testing.md) — Eliminating E2E flakiness.
