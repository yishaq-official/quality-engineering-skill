# Finding Report Template

> **Authoring Rules:**
> - Group identical issues sharing one root cause into a single finding and list affected locations together.
> - Keep **Severity** (contextual impact) strictly separate from **Confidence** (evidence strength).
> - Never reproduce raw credentials, API keys, or session tokens in **Evidence**—reference file/line and redacted type only.
> - Never submit a finding without an actionable technical explanation grounded in inspected files.

---

### [`<FINDING-ID>`] `<Specific, Descriptive Finding Title>`

- **Domain:** `<e.g., Authorization | Application Security | Database Concurrency | Testing | Error Handling>`
- **Severity:** `<Critical | High | Medium | Low | Informational>`
- **Confidence:** `<Confirmed | High confidence | Moderate confidence | Low confidence>`
- **Status:** `<Open | In Progress | Fixed - Unverified | Verified Resolved | Partially Fixed | Accepted Risk | False Positive>`
- **Location:** `<path/to/file.ext#L10-L35 (and symbol name)>`

**Evidence**

Describe or quote the minimal relevant implementation, configuration, or observed test/audit output supporting the finding (redacting any secrets).

**Technical Explanation**

Explain the underlying mechanism: how data flows, why existing middleware/framework defaults do not prevent the issue, and what invariant breaks.

**Impact**

Explain what can happen in this application's context, who can trigger it, under what preconditions, and what mitigating controls (if any) limit blast radius.

**Recommendation**

Provide a minimal, compatible correction tailored to the project's existing stack and architecture, noting any operational side effects (e.g., data migration, secret rotation, backward compatibility).

**Verification**

Describe concrete steps or automated tests (unit, integration, negative security, or runtime checks) that confirm the correction resolves the root cause without regressions.

**Verification Not Performed / Scope Caveats** *(optional — include when Confidence < `Confirmed` or checks could not run)*

List specific runtime checks, middleware/gateway configs, or tests that could not be inspected or executed here.
