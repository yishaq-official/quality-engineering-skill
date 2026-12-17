# Finding Management

## Purpose and Scope

Consistent finding management ensures every reported issue is **traceable, non-duplicative, actionable, and grounded in technical evidence**—so developers spend time fixing root causes rather than sorting through vague or repetitive alerts.

---

## 1. Standard Finding Structure

For formal assessments or detailed reviews, structure each finding with twelve explicit fields:

- **Finding ID:** Stable sequential/scoped identifier (e.g., `QE-SEC-001`, `QE-DB-002`) for tracking across remediation and verification cycles.
- **Title:** Specific, concise description of the actual flaw (e.g., *"Missing tenant ownership filter in invoice PDF download"* rather than *"Access Control Issue"*).
- **Domain:** Primary knowledge area (e.g., Authorization, Database Concurrency, Error Handling).
- **Severity:** `Critical` | `High` | `Medium` | `Low` | `Informational`.
- **Confidence:** `Confirmed` | `High confidence` | `Moderate confidence` | `Low confidence`.
- **Status:** `Open` | `In Progress` | `Fixed - Unverified` | `Verified Resolved` | `Partially Fixed` | `Accepted Risk` | `False Positive`.
- **Location:** Exact affected file path(s), symbol names, and line ranges.
- **Evidence:** Exact observed implementation, configuration, or test behavior proving the issue (**never reproduce raw secret/credential values**).
- **Technical Explanation:** *How* the implementation creates the defect or bypasses the boundary.
- **Impact:** Concrete consequences and preconditions under which they occur.
- **Recommended Correction:** Minimal, compatible, context-appropriate fix.
- **Verification Approach:** Exact tests or inspection checks confirming the fix works and avoids regressions.

Never report a finding without a meaningful technical explanation and specific affected location.

---

## 2. Deduplication and Root-Cause Grouping

Do **not** generate ten separate Critical findings because ten route handlers call one shared `buildQuery()` helper or miss one global middleware.

- **Group by root cause:** Create one finding pointing to the shared helper/middleware and list the affected call sites or endpoints underneath.
- **Separate distinct root causes:** If two endpoints have independent authorization flaws with different fixes, keep them as separate findings so remediation verification can track each independently.

---

## 3. Finding Lifecycle Hygiene

- When revisiting a codebase after fixes, update existing Finding IDs rather than silently dropping them or duplicating them as brand-new IDs.
- Distinguish `Fixed - Unverified` (code looks patched by inspection or developer claims fixed, tests not yet re-run) from `Verified Resolved` (inspected + verified with tests/evidence).

---

## 4. Proportionality for Lightweight Reviews

For quick inline code reviews or narrow implementation guidance, communicate the core substance cleanly (where, why it matters, severity, how to fix, how to verify) without forcing heavy multi-page formal finding blocks when brevity serves the developer better.

---

## Related References

- [severity-and-confidence.md](./severity-and-confidence.md) — Assigning Severity and Confidence accurately.
- [remediation-and-verification.md](./remediation-and-verification.md) — Updating finding status honestly after fixes.
- [assessment-reporting.md](./assessment-reporting.md) — Integrating findings into overall reports and outcomes.
