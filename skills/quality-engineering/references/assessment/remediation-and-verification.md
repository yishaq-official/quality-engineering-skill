# Remediation and Verification

## Purpose and Scope

Identifying problems is only half of quality engineering. Assisting with remediation and **verifying that fixes actually resolve root causes without introducing regressions** closes the engineering loop.

**Core rule:** Never mark an issue resolved merely because a file was edited or a developer says "fixed."

---

## 1. Remediation Assistance Discipline

When helping developers fix an identified issue:
1. **Recommend minimal, compatible changes:** Fix the root cause cleanly within the existing architecture; preserve public contracts and unrelated working behavior.
2. **Avoid gratuitous refactoring:** Do not bundle unrelated style rewrites or architectural overhauls into a targeted bug/security fix—this obscures the security diff and elevates regression risk.
3. **Call out operational side effects:**
   - Adding a `UNIQUE` index on an existing table may fail if duplicate rows already exist in production—note backfill/dedup steps.
   - Rotating a leaked JWT signing secret invalidates existing user sessions—note rollout expectations.
   - Tightening API validation may break undocumented legacy clients—check compatibility.
4. **Address full remediation, not just symptom hiding:** E.g., removing a committed API key from git HEAD is **not** full remediation—the exposed key must also be **revoked and rotated**.
5. **Specify required verification tests:** Recommend or write unit, integration, boundary, or negative security tests that fail before the fix and pass after it.

---

## 2. Post-Remediation Verification Workflow

When asked to verify a correction against earlier findings or a fix diff:

1. **Re-read the original finding and evidence:** Confirm the exact root cause, affected boundaries, and attack/failure vector.
2. **Inspect the modified implementation *and* sibling paths:**
   - Did the fix address the root cause or only paper over one symptom/branch?
   - Were all sibling endpoints, GraphQL resolvers, batch routes, or background workers sharing the same flaw also updated?
3. **Check for newly introduced regressions or bypasses:**
   - Did adding a check break legitimate users/roles?
   - Did a naive filter (`replace("../", "")`, substring origin match) leave trivial bypasses?
   - Did error handling fail open or swallow exceptions?
4. **Verify tests and run checks (when permitted):**
   - Run relevant test suites and inspect new regression tests to confirm they genuinely assert the fixed invariant (not mocked away or skipped).
5. **Update status strictly on evidence:**
   - **`Verified Resolved`:** Root cause fixed across scope, no new regressions found, verification checks/tests observed passing.
   - **`Fixed - Unverified`:** Patch appears complete by code inspection, but required runtime/integration tests or environment checks could not be executed.
   - **`Partially Fixed`:** Primary path fixed, but sibling endpoint, edge case, or operational action (e.g., key rotation) remains incomplete.
   - **`Open`:** Proposed change fails to eliminate the flaw or introduces an equivalent bypass.

---

## Practical Example: Incomplete Fix Detection During Verification

- **Original Finding:** `POST /api/orders/:id/cancel` checked authentication but lacked ownership verification (`order.userId === req.user.id`), allowing any user to cancel another user's order (High / Confirmed).
- **Submitted Fix:** Developer hid the "Cancel" button in the React UI for non-owners and added an ownership check on `GET /api/orders/:id`, but forgot `POST /api/orders/:id/cancel` still updated by `id` alone!
- **Verification Outcome:** Mark **`Open`** (or `Partially Fixed` if `GET` was also listed), explain clearly that UI hiding + `GET` check leaves `POST /api/orders/:id/cancel` directly exploitable via API calls, and provide the server-side `WHERE id = ? AND user_id = ?` correction + negative integration test.

---

## Related References

- [finding-management.md](./finding-management.md) — Updating finding statuses and tracking remediation.
- [remediation-report.md](../../templates/remediation-report.md) — Structured remediation verification output format.
- [end-to-end-and-regression-testing.md](../testing/end-to-end-and-regression-testing.md) — Writing durable regression tests.
- [security-testing.md](../testing/security-testing.md) — Negative authorization/security verification tests.
