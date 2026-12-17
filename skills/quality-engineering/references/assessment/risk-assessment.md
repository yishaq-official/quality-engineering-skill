# Risk Assessment

## Purpose and Scope

Not all defects carry equal urgency. Risk assessment translates technical findings into **prioritized engineering decisions** based on actual impact and likelihood within the project's real environment—never by matching vulnerability buzzwords or mechanical rule weights.

---

## The Seven Dimensions of Contextual Risk

Evaluate every candidate finding across these dimensions:

| Dimension | Questions to Answer |
| :--- | :--- |
| **1. Potential Impact** | If triggered or exploited, what breaks? (Cross-tenant data breach, auth bypass, financial/data corruption, prolonged outage, minor UI glitch, local maintainability drag?) |
| **2. Likelihood** | How likely is exploitation or accidental failure under normal/adversarial operation? (Occurs on every retry vs. requires rare admin misconfiguration?) |
| **3. Exposure** | Who can reach this code path? (Unauthenticated public internet, any registered user, privileged admin only, internal worker, local CLI developer?) |
| **4. Data & Action Sensitivity** | What assets sit behind it? (Credentials, payment flows, PII, tenant boundaries vs. public catalog or disposable cache?) |
| **5. Ease of Triggering** | Does triggering require a trivial URL/ID change (`?id=2`), or chaining multiple unlikely preconditions? |
| **6. Mitigating Controls** | Do upstream auth checks, network isolation, rate limits, DB constraints, or framework defaults reduce real-world impact or exploitability? |
| **7. Application Context** | Is this a production multi-tenant SaaS, a regulated system, a prototype, or a single-user local tool? |

---

## Risk Reasoning Examples (Same Technical Pattern, Different Risk)

### Example A: Unparameterized SQL String Interpolation
- **On a public search endpoint (`GET /products?q=...`):** **Critical risk** — unauthenticated internet exposure directly to the primary database.
- **On an internal build-time code generator reading a static checked-in JSON file:** **Low/Informational risk** — no untrusted input crosses a boundary (though switching to safe parameterization is still good hygiene).

### Example B: Missing Rate Limiting on an Endpoint
- **On `POST /auth/otp/verify` (6-digit code) with no WAF/gateway limit:** **High risk** — trivial brute-force bypass of authentication.
- **On `GET /api/admin/system-info` behind admin-only auth:** **Low risk** (or covered by upstream gateway limits).

### Example C: Unbounded Memory Buffering of File Uploads
- **On a public user-avatar upload endpoint:** **High risk** — trivial Denial of Service via large concurrent uploads.
- **On an admin-only seed CLI importing a trusted local 2 MB CSV:** **Low/Informational risk**.

---

## Avoiding Risk Distortion

- **Do not treat CVSS Base scores or vulnerability names as final severity:** Always incorporate environmental exposure, reachability, and mitigating controls (see [cwe-resources.md](../standards/cwe-resources.md)).
- **Balance immediate correctness/security risks against long-term structural risks:** Active financial race conditions or BOLA vulnerabilities outrank stylistic debt; high-interest structural debt causing recurring production bugs outranks isolated legacy clutter.
- **Rank remediation pragmatically:** Group recommendations so teams address urgent blockers first without getting buried under dozens of minor polish items.

---

## Related References

- [severity-and-confidence.md](./severity-and-confidence.md) — Mapping contextual risk to formal Severity levels while tracking Confidence separately.
- [finding-management.md](./finding-management.md) — Structuring and deduplicating findings cleanly.
- [cwe-resources.md](../standards/cwe-resources.md) — Understanding weakness types vs. contextual risk.
