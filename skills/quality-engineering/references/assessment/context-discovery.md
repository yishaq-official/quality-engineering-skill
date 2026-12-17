# Context Discovery and Applicability

## Purpose and Scope

Engineering judgment depends on context. Applying identical rules to a static landing page, a single-tenant internal CLI, and a multi-tenant financial API produces noisy, counterproductive advice.

**Core rule:** Inspect existing project artifacts to understand what the system actually is *before* judging it—while keeping discovery proportionate to the user's task.

---

## 1. Proportionate Discovery by Request Type

Never force a 10-minute full-repository audit on a narrow question:

| Request Scope | Discovery Depth Needed |
| :--- | :--- |
| **Implementation guidance / small helper** | Inspect target module, immediate imports, language/framework conventions, and relevant tests |
| **Feature or PR/diff review** | Inspect changed files, callers/callees, shared middleware/validation/auth hooks, and affected tests |
| **Full-project / security assessment** | Systematic inspection of manifests, architecture, auth/authZ, data layer, external integrations, configs, and test suite |

Prefer reading project files (manifests, configs, routers, schemas, tests) over asking the developer questions whose answers already exist in the repository.

---

## 2. What to Discover in a Project

When broader context is needed, inspect:
- **Application type & interfaces:** Frontend SPA/SSR, REST/GraphQL API, full-stack monolith, CLI, worker, mobile/desktop, or data pipeline.
- **Stack & versions:** `package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`, `pom.xml`, and lockfiles—framework version often determines built-in defaults (auto-escaping, CSRF, cookie flags).
- **Architecture & entry points:** Routers, middleware chains, composition roots, database clients, and background job definitions.
- **Identity & access model:** Cookie sessions, JWTs, OAuth/OIDC, API keys, user roles, and whether multi-tenancy exists.
- **Data sensitivity & persistence:** Relational vs. NoSQL engines, PII, credentials, financial/health records, file uploads.
- **External integrations:** Outbound HTTP partners, webhooks, email/SMS, payment providers.
- **Verification & deployment clues:** Test directories/runners, CI workflows, Dockerfiles, IaC (or note explicitly when deployment config is absent).

---

## 3. Context Classification (Guides, Not Blinders)

Classify characteristics (e.g., *full-stack + cookie auth + PostgreSQL + single-tenant* or *pure static React frontend*) to select which reference domains to load. Classifications guide investigation—they never forbid inspecting adjacent areas if evidence reveals an unexpected boundary (e.g., an ostensibly static frontend embedding an API proxy route).

---

## 4. Applicability Filtering (The Seven-Question Gate)

Before recommending or flagging any engineering practice, evaluate:

1. **Architectural fit:** Does this practice apply to this application's architecture?
2. **Feature presence:** Does the implementation actually contain the relevant functionality (e.g., webhooks, file uploads, multi-tenancy)?
3. **Active risk:** Is the associated failure or threat scenario realistically present?
4. **Requirement proportionality:** Is the control necessary given data sensitivity and criticality?
5. **Existing equivalent controls:** Does the framework, middleware, database, or gateway already address it?
6. **Complexity trade-off:** Would introducing this practice create unjustified operational or maintenance complexity?
7. **Evidentiary verifiability:** Can this requirement actually be verified from the available code/artifacts, or is it deployment-dependent?

---

## 5. Technology-Specific Framework Awareness

Never assume one universal implementation model:
- Inspect framework defaults first (e.g., Django's `CsrfViewMiddleware`, Rails ActiveRecord parameterization, React JSX auto-escaping, Express's explicit lack of default security headers).
- Check whether framework protections are **active** or **explicitly bypassed** (`@csrf_exempt`, `$queryRawUnsafe`, `dangerouslySetInnerHTML`, `verify=False`).
- Prefer established framework mechanisms over custom reimplementations.

---

## Practical Example: Applicability Filtering in Action

- **Case 1 (Static portfolio frontend):** Load [frontend-quality.md](../architecture/frontend-quality.md), XSS/URL parts of [application-security.md](../security/application-security.md), and relevant [testing-fundamentals.md](../testing/testing-fundamentals.md). **Do not** load database locking, Redis scaling, or backend rate-limiting guidance.
- **Case 2 (Multi-tenant SaaS API):** Load [authorization.md](../security/authorization.md), [api-security.md](../security/api-security.md), [query-quality.md](../database/query-quality.md), and [security-testing.md](../testing/security-testing.md) to trace tenant isolation across middleware, queries, caches, and tests.

---

## Related References

- [reasoning-and-investigation.md](./reasoning-and-investigation.md) — Following context discovery with structured code investigation.
- [application-architecture.md](../architecture/application-architecture.md) — Recognizing architectural styles and boundaries.
- [security-foundations.md](../security/security-foundations.md) — Distinguishing source-verifiable from deployment-dependent controls.
