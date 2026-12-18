# Assessment Reporting and Outcomes

## Purpose and Scope

Assessment reporting communicates engineering conclusions **clearly, proportionately, and honestly**—equipping developers and stakeholders to act without drowning small tasks in boilerplate or overclaiming guarantees that evidence cannot support.

---

## 1. Proportionate Communication Modes

Match output structure to the user's request:
- **Implementation guidance / quick question:** Concise, actionable architectural/security advice, edge cases, and test ideas—do not emit a formal audit report.
- **Small feature / PR diff review:** Summarize scope reviewed, highlight confirmed/potential defects with exact locations, minimal fixes, and missing tests; note positive practices briefly.
- **Formal quality or security assessment:** Produce a complete structured report covering scope, methodology, areas inspected/excluded, outcome, prioritized findings, positives, recommendations, and limitations.

Every finding communicated (formally or inline) must answer six questions: **what** is wrong, **where** it occurs, **why** it matters, **how serious** it is (plus confidence), **how** to fix it, and **how** to verify the fix.

---

## 2. Formal Assessment Outcomes

Use exactly these four outcomes for formal assessments:

| Outcome | Meaning | Criteria |
| :--- | :--- | :--- |
| **PASS** | No blocking issues identified within the assessed scope | Zero `Confirmed` or `High confidence` Critical/High issues; core invariants within inspected scope hold |
| **PASS WITH WARNINGS** | No blocking issues, though relevant improvements or lower-priority weaknesses remain | No Critical/High blockers, but Medium/Low issues, test gaps, or non-blocking risks need attention |
| **FAIL** | One or more blocking issues require remediation | One or more `Confirmed` or `High confidence` Critical or High issues identified |
| **INCOMPLETE** | Insufficient evidence prevents a reliable conclusion | Key files inaccessible, required verification tools unavailable, critical scope uninspected, or primary goal is verifying deployment-dependent readiness on a source-only repo |

**Mandatory disclaimer rule:** A **`PASS` is never a guarantee of absolute security, correctness, or production readiness.** It reflects only the evidence observed within the explicitly stated scope and assumptions.

### Distinguishing `PASS WITH WARNINGS` vs. `INCOMPLETE`

- **Use `PASS WITH WARNINGS`** when the requested source/code assessment scope *was* thoroughly inspectable, no Critical/High blockers exist, and only lower-severity issues or out-of-scope deployment items remain (e.g., *a source-code review of a Go API finds clean auth and parameterized SQL, one Medium missing pagination cap, and no Terraform files in the repo* -> `PASS WITH WARNINGS` plus a *Deployment-Dependent Verification Gaps* section).
- **Use `INCOMPLETE`** when essential evidence required to answer the user's primary question is missing or inaccessible (e.g., *a stakeholder asks to verify production TLS, WAF rules, and backup recovery on a source-only repo*, *auth/payment modules are excluded or missing*, or *tests cannot run where runtime verification is critical to the verdict*).

---

## 3. Mandatory Transparency and Honest Limitations

Every formal assessment must state explicitly:
1. **Assessed Scope & Areas Investigated:** Exact files, modules, or endpoints inspected and which tools/tests were actually executed (never extrapolate unrun tests as passing).
2. **Areas Not Investigated:** Excluded directories, third-party services, or skipped checks.
3. **Deployment-Dependent Verification Gaps:** Clearly list only the runtime/infrastructure items relevant to the project's actual architecture that remain unverifiable from source code alone—such as:
   - Production HTTPS/TLS certificates, cipher configuration, and HSTS enforcement.
   - Reverse-proxy/WAF rate limiting and security headers set outside the repository.
   - Secret manager IAM policies and whether production credentials were rotated.
   - Database backup execution, encryption, and **actual restoration testing**.
   - Live monitoring, alerting, and log retention policies.
4. **Positive Engineering Observations:** Acknowledge well-implemented controls (e.g., clean tenant scoping, consistent schema validation, strong integration tests) so feedback remains balanced and credible.

---

## 4. Forbidden Claims

Never state or imply:
- *"The application is 100% secure / bug-free / production-ready."*
- *"All vulnerabilities have been eliminated."*
- *"TLS, backups, or production monitoring are properly configured"* without direct runtime/infrastructure evidence.
- *"All tests pass"* unless you actually observed the test run pass after the latest edits.

---

## Related References

- [context-discovery.md](./context-discovery.md) — Defining scope and applicability honestly.
- [severity-and-confidence.md](./severity-and-confidence.md) — Calibrating blockers vs. warnings vs. unverified items.
- [finding-management.md](./finding-management.md) — Structuring individual findings cleanly.
- [remediation-and-verification.md](./remediation-and-verification.md) — Updating assessment conclusions after fixes.
