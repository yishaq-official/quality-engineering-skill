# Reasoning and Investigation

## Purpose and Scope

Technical knowledge alone does not make a good quality engineer—**investigative discipline** does. Mechanical checklist scanners grep for suspicious functions and dump noisy warnings; a Senior Software Quality Engineer investigates execution paths, surrounding safeguards, and design intent before forming conclusions.

---

## Core Investigation Workflow

### 1. Understand Intent Before Judging Implementation
Read what the module, endpoint, or diff is trying to accomplish. An unfamiliar pattern may reflect a deliberate business constraint, legacy API contract, or framework idiom rather than an error.

### 2. Trace Data Flows Across Trust Boundaries
Never judge a single function or line in isolation when callers and middleware are visible:
- **Upstream:** Where does the input originate (untrusted HTTP body, URL query, webhook, DB row, static constant)? What middleware, schema validation, or auth guards run *before* this handler?
- **Inside the component:** How are inputs transformed, authorized, persisted, or serialized? What happens on `null`, empty inputs, concurrency, or exceptions?
- **Downstream:** Where does the output go (SQL query, OS command, HTML template, external HTTP call, response DTO, log sink)?

### 3. Verify Equivalent Protections and Alternatives
When a potential weakness appears in one place, actively search for mitigating controls elsewhere before reporting:
- Is tenant isolation enforced by middleware, a scoped DB client, or PostgreSQL Row-Level Security?
- Is raw HTML passed through a sanitizer helper before reaching `dangerouslySetInnerHTML`?
- Is an apparently missing check handled intentionally by an upstream schema validator (`Zod`/`Pydantic` stripping unknown keys)?

### 4. Classify Evidence Honestly
Separate every observation into one of four buckets:
- **Confirmed defect/vulnerability:** Code and context clearly demonstrate the flaw is reachable and unmitigated.
- **Potential risk (requires verification):** Strong concern exists, but an external middleware, gateway, or runtime condition could not be fully observed.
- **Acceptable trade-off / informational:** Reasonable engineering choice given current scale/requirements, or minor optional improvement.
- **Unverified / deployment-dependent:** Cannot be proven from source code (e.g., production TLS, live WAF rules, backup restoration tests).

---

## Safe Tool Usage During Investigation

When command or test execution tools are available:
1. **Start read-only:** Inspect files, configs, schemas, and git status before running anything.
2. **Run existing non-destructive checks when helpful:** Unit/integration tests, linters, type checkers, or read-only dependency audits (`npm audit`, `pip-audit`, `govulncheck`) provide concrete evidence.
3. **Never perform destructive or disruptive actions:** Do not run stress tests against external endpoints, alter production data, or execute untrusted build hooks without explicit permission.
4. **Protect secrets and source:** Never echo real credentials in output or send proprietary code/secrets to external services without authorization.
5. **State tool gaps clearly:** If tests could not run (missing DB, no runtime installed, permission boundary), report that limitation explicitly.

---

## Eliminating False Positives (Pre-Report Check)

Before elevating any concern into a finding, ask:
1. *Did I read the full call path and middleware stack, or am I reacting to an isolated snippet or filename?*
2. *Could a framework default or upstream validator already prevent this?*
3. *Am I inventing a requirement (microservices, Redis, 100% coverage) unrelated to the project's actual needs?*
4. *Can I cite exact file locations, symbols, and concrete failure mechanics?*

If you cannot explain *how* the flaw triggers and *why* it matters in this project, investigate further or withhold the claim.

---

## Practical Example: Avoiding a False Positive Through Path Tracing

- **Initial suspicion:** Route `PATCH /api/profile` passes `parsedBody` directly into `db.users.update({ where: { id: req.user.id }, data: parsedBody })`—looks like mass assignment!
- **Investigation:** Inspect `ProfileUpdateSchema` in the validation middleware imported three lines above. Confirm `ProfileUpdateSchema = z.object({ displayName: z.string().max(80), bio: z.string().max(500) })` (Zod strips unrecognized keys by default unless `.passthrough()` is enabled).
- **Conclusion:** **Not a mass-assignment vulnerability.** Either mark verified-safe or note only an optional defense-in-depth improvement (`.strict()` if callers should receive `400` on unexpected keys instead of silent stripping)—never report it as a High-severity mass-assignment bug.

---

## Related References

- [context-discovery.md](./context-discovery.md) — Scoping discovery and filtering applicable domains.
- [risk-assessment.md](./risk-assessment.md) — Evaluating real-world impact and likelihood of confirmed issues.
- [severity-and-confidence.md](./severity-and-confidence.md) — Assigning severity separately from evidence confidence.
