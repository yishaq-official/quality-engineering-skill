# Severity and Confidence Classification

## Purpose and Scope

Quality assessments lose credibility when **how bad an issue would be** (Severity) gets conflated with **how sure we are that it exists** (Confidence). Keeping them strictly separate lets engineers act decisively on proven blockers while investigating plausible risks honestly.

---

## 1. Severity Levels (Contextual Impact & Urgency)

Determine severity using [risk-assessment.md](./risk-assessment.md) dimensions—never fixed keyword rules:

| Severity | Definition | Typical Examples |
| :--- | :--- | :--- |
| **Critical** | Severe issue with potentially catastrophic consequences: major unauthorized access, widespread data/tenant compromise, critical integrity/financial failure, or pre-auth RCE | Unauthenticated SQL/command injection; cross-tenant BOLA exposing all customer data; hardcoded production signing key allowing trivial auth bypass |
| **High** | Significant security, correctness, or reliability weakness requiring prompt remediation | Authenticated privilege escalation; missing ownership check on sensitive user actions; concurrency race allowing double-spend; password stored with unsalted SHA-256 |
| **Medium** | Meaningful weakness that should be addressed, though mitigated or lacking immediate critical blast radius | Missing rate limiting on non-critical endpoints; N+1 query causing noticeable latency on growing tables; missing negative/regression tests on key logic; weak cookie flags on non-sensitive flows |
| **Low** | Minor quality, maintainability, or defense-in-depth concern with limited direct risk | Redundant helper duplication; overly verbose internal warning logs; missing defensive header on low-risk endpoint |
| **Informational** | Observation, optional improvement, architectural trade-off note, or unverified deployment reminder | Suggested future refactoring if domain grows; reminder to verify production TLS/backup restore tests outside repo scope |

---

## 2. Confidence Levels (Strength of Supporting Evidence)

Confidence reflects **what the observed code, configuration, and tests actually prove**:

| Confidence | Definition | Criteria |
| :--- | :--- | :--- |
| **Confirmed** | Evidence sufficiently establishes the problem | Directly observed vulnerable/broken code path, traced from entry to sink, with no mitigating control in scope (or proven by failing test) |
| **High confidence** | Strong evidence exists, though a minor execution detail remains unverified | Clear defect in inspected code, but one external caller, framework flag, or runtime config could not be checked directly |
| **Moderate confidence** | A plausible problem exists, but additional investigation is needed | Suspicious pattern or incomplete boundary seen, where an uninspected gateway, middleware, or external service might mitigate or alter behavior |
| **Low confidence** | Insufficient evidence for a reliable conclusion | Ambiguous or incomplete code/config visibility; report only as an open question/verification item, never as a confirmed finding |

---

## 3. Rules for Combining Severity and Confidence

- **Never inflate confidence:** If you haven't traced the middleware or checked whether a framework default handles it, do not mark it `Confirmed`.
- **Never lower severity just because confidence is moderate:** An unverified potential cross-tenant leak is still **High/Critical severity** with **Moderate confidence** (meaning "investigate urgently to confirm or rule out"), not "Low severity."
- **Do not fail a build on Low-confidence speculation:** Only `Confirmed` or `High confidence` Critical/High findings justify a `FAIL` outcome (see [assessment-reporting.md](./assessment-reporting.md)); unresolved plausible High/Critical risks with insufficient evidence may warrant `INCOMPLETE` or explicit verification follow-up.

---

## Practical Example

- **Observed:** Webhook endpoint `POST /webhooks/billing` verifies an HMAC header only inside `if (process.env.WEBHOOK_SECRET)`—and `process.env.WEBHOOK_SECRET` is optional in the env schema, though production deployment env files are outside the repo.
- **Classification:**
  - **Severity:** `High` (if unset in production, anyone can forge billing webhook events).
  - **Confidence:** `High confidence` (fail-open conditional in source code is `Confirmed`, while whether production env actually sets `WEBHOOK_SECRET` is deployment-dependent).
- **Action:** Recommend failing closed if `WEBHOOK_SECRET` is absent rather than skipping signature verification.

---

## Related References

- [risk-assessment.md](./risk-assessment.md) — Inputs driving severity calibration.
- [finding-management.md](./finding-management.md) — Recording severity, confidence, and status consistently.
- [assessment-reporting.md](./assessment-reporting.md) — How severity and confidence govern final outcomes (`PASS` / `FAIL` / `INCOMPLETE`).
