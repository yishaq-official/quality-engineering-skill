# Quality Assessment Report Template

> **Usage Note:** Use this template for formal or comprehensive quality/security assessments. Do **not** force narrow implementation questions or small feature diff reviews into a full formal report—adapt output depth to the requested scope.

---

# Quality Assessment Report: `<Project / Component Name>`

- **Assessment Date:** `<YYYY-MM-DD>`
- **Assessed Target:** `<Repository / Commit / Branch / Directory>`
- **Assessment Objective:** `<e.g., Pre-release security & reliability assessment / Architecture & code quality review>`
- **Requested Scope:** `<Full repository | Specific module/API | Feature diff>`

---

## 1. Project Context & Technology Stack

- **Application Type:** `<e.g., Multi-tenant SaaS REST API | Static Frontend SPA | Full-stack Monolith>`
- **Languages & Frameworks:** `<e.g., TypeScript 5, Node 20, Express 4, React 18>`
- **Data Stores & Integrations:** `<e.g., PostgreSQL 16 (Prisma), Stripe Webhooks>`
- **Authentication / Tenancy Model:** `<e.g., Cookie sessions + RBAC + org-level tenancy>`

---

## 2. Assessment Methodology

Summarize how evidence was gathered:
- Files, entry points, schemas, and configurations inspected.
- Domain references applied (and domains intentionally excluded as non-applicable).
- Non-destructive checks executed (e.g., unit/integration test suite, typechecker, dependency audit) and their actual observed output.

---

## 3. Scope Coverage & Limitations

### Areas Investigated
- `<e.g., src/routes/auth*, src/middleware/tenant*, prisma/schema.prisma, tests/integration/>`

### Areas Not Investigated
- `<e.g., Infrastructure Terraform repo (out of scope), legacy CLI scripts>`

### Verification Limitations & Deployment-Dependent Assumptions
- `<Explicitly list what cannot be verified from source code alone: live TLS termination, WAF/gateway rate limits, production secret rotation, backup restoration testing, runtime monitoring/alerting, or test suites that could not run in this environment.>`

---

## 4. Overall Assessment Outcome

**Outcome:** `<PASS | PASS WITH WARNINGS | FAIL | INCOMPLETE>`

**Summary Rationale:** `<2–4 sentences explaining why this outcome was selected based on confirmed/high-confidence findings and remaining gaps.>`

> *Note: A `PASS` outcome indicates no blocking issues were identified within the assessed scope; it is not a guarantee of complete security, correctness, or production readiness.*

---

## 5. Summary of Important Findings

| ID | Title | Domain | Severity | Confidence | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `QE-001` | `<Short title>` | `<Domain>` | `<Critical/High/Medium/Low/Info>` | `<Confirmed/High/Moderate/Low>` | `Open` |

---

## 6. Detailed Findings

*(Repeat the structure from [finding-report.md](./finding-report.md) for each finding, grouped by root cause and ordered from highest to lowest contextual risk.)*

---

## 7. Positive Engineering Observations

Highlight well-implemented patterns observed during inspection (e.g., consistent schema validation at route boundaries, parameterized ORM queries, clean test isolation, built-in framework CSRF protections properly enabled).

---

## 8. Prioritized Recommendations

1. **Immediate (Blocking / High Risk):** `<Actions required before release or merge>`
2. **Near-Term (Medium Risk / Quality & Test Gaps):** `<Targeted improvements>`
3. **Environment / Operational Verification:** `<Deployment-dependent items the engineering/ops team should verify outside source review>`
