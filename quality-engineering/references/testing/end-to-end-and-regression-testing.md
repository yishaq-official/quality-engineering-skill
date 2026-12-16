# End-to-End and Regression Testing

## Purpose and Scope

End-to-end (E2E) tests validate **complete user workflows across real UI, API, and persistence layers**, while regression testing ensures **fixed bugs and critical invariants stay fixed as the codebase evolves**.

Because full-browser E2E suites are the slowest and most expensive tests to maintain, they must be kept **focused, deterministic, and reserved for high-value journeys**—not used to exhaustively test every edge case already cheaper to verify in unit or API tests.

---

## 1. End-to-End (E2E) Testing Strategy

### What Belongs in E2E Tests
- Core revenue, authentication, and multi-step user journeys (sign-up/login, critical create-edit-submit flows, checkout, role-restricted navigation).
- Frontend-backend integration points that unit/API tests cannot see together (routing, cookie persistence across reloads, real form submission, client error banners, CORS/CSP breakage).

### What Does *Not* Belong in E2E Tests
- Testing 20 field-validation permutations, boundary rounding math, or every HTTP status code through a headless browser—push those down to unit or API integration tests.

### Eliminating E2E Flakiness
- **Never use arbitrary `sleep(2000)` / fixed timeouts:** Use web-first auto-waiting assertions and explicit network/DOM readiness signals (e.g., Playwright `expect(locator).toBeVisible()`, waiting on specific API responses).
- **Use stable, accessible selectors:** Prefer `getByRole`, `getByLabel`, `getByText`, or explicit `data-testid` attributes over brittle CSS class chains or XPaths tied to styling.
- **Isolate test state:** Create unique test users/data per test or reset state cleanly so parallel browser workers never collide on the same record.

---

## 2. Regression Testing Discipline

### Bug-to-Regression Workflow
Every confirmed functional or security defect discovered during development or review should produce a regression test:
1. Write a test that **reproduces the exact failure** (confirms it fails before the fix).
2. Implement the minimal fix.
3. Verify the regression test passes afterward alongside the existing suite.
4. **Place the regression test at the lowest, fastest effective level:** If a billing bug happened in `calculateDiscount()`, add a unit test; if it happened in SQL filtering or middleware ordering, add an API integration test; if it happened in a client state race, add a component/E2E test.

### Characterization Tests Before Refactoring
When modifying complex, untested legacy logic, write characterization tests first to capture existing externally observable behavior—preventing accidental behavior changes during cleanup (see [technical-debt.md](../engineering-foundations/technical-debt.md)).

---

## How to Investigate E2E and Regression Practices

1. **Inspect E2E specs (`playwright`, `cypress`, `selenium`):** Check selector stability, presence of arbitrary `waitForTimeout`/`sleep`, and whether tests share mutable global accounts.
2. **Assess suite proportionality:** Look for bloated E2E suites duplicating unit-level validation checks, or missing smoke coverage on critical login/checkout flows in user-facing apps.
3. **Check regression coverage on recent fixes:** When reviewing a bug-fix diff or PR, verify whether a test was added that actually fails without the fix.

---

## Practical Example: Flaky Time-Based E2E Test vs. Deterministic Web-First E2E

### Flawed E2E Test (Playwright)

```typescript
test("user can create a project", async ({ page }) => {
  await page.goto("/login");
  await page.locator(".btn-primary").first().click(); // brittle CSS selector
  await page.fill("input[name=email]", "shared-user@example.com");
  await page.fill("input[name=password]", "Password123!");
  await page.click("button[type=submit]");
  await page.waitForTimeout(2000); // arbitrary sleep!
  await page.click("text=New Project");
  await page.fill(".modal input", "Alpha");
  await page.click("text=Save");
  expect(await page.locator(".project-card").count()).toBe(1); // fails if shared user has old projects or race!
});
```

**Why it is flawed:** Uses fragile styling selectors (`.btn-primary`, `.modal input`), relies on a shared user account (breaks under parallel runs or re-runs), uses a racy 2-second sleep, and performs a non-retrying `.count()` snapshot assertion.

### Improved E2E Test (Playwright)

```typescript
test("authenticated user can create and view a new project", async ({ page, request }) => {
  const user = await seedUniqueUser(request);
  const projectName = `Project-${crypto.randomUUID().slice(0, 8)}`;

  await page.goto("/login");
  await page.getByLabel("Email").fill(user.email);
  await page.getByLabel("Password").fill(user.password);
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page).toHaveURL(/\/dashboard/);
  await page.getByRole("button", { name: "New Project" }).click();
  await page.getByLabel("Project name").fill(projectName);
  await page.getByRole("button", { name: "Save" }).click();

  await expect(page.getByRole("heading", { name: projectName })).toBeVisible();
});
```

**Why it is appropriate:** Uses unique per-test data, accessible semantic locators (`getByLabel`, `getByRole`), and auto-retrying web-first assertions (`toHaveURL`, `toBeVisible`)—eliminating arbitrary sleeps and cross-test collisions while simultaneously verifying accessibility semantics.

---

## Common False Positives

- **Demanding E2E browser suites on early prototypes, internal CLIs, or pure backend APIs:** Recommend E2E only when a user-facing multi-layer flow justifies the maintenance cost.
- **Flagging short E2E suites (5–15 critical-journey tests) as "incomplete":** A lean, rock-solid critical-path E2E suite backed by thorough API integration and unit tests is the gold standard.

---

## Related References

- [testing-fundamentals.md](./testing-fundamentals.md) — Balancing unit, integration, and E2E layers.
- [test-quality-and-coverage.md](./test-quality-and-coverage.md) — Determinism, isolation, and test data hygiene.
- [frontend-quality.md](../architecture/frontend-quality.md) — Accessible DOM semantics and async UI states.
