# Example: Good Quality & Security Assessment

This worked example demonstrates how a Senior Software Quality Engineer conducts an evidence-based assessment—starting from context discovery, tracing boundaries, calibrating Severity vs. Confidence, acknowledging positive controls, and documenting deployment-dependent limits honestly.

---

## Scenario

The developer requests a pre-release quality and security assessment of a B2B multi-tenant project-tracking API (`Node.js 20`, `Express 4`, `Prisma + PostgreSQL 16`, `Stripe` billing webhooks, `Vitest` integration tests). No Terraform/cloud deployment configs are inside the repository.

---

## Step 1: Context Discovery & Knowledge Selection

1. Inspected `package.json`, `prisma/schema.prisma`, `src/app.ts`, `src/routes/*`, `src/middleware/*`, and `tests/integration/*`.
2. **Classification:** Multi-tenant SaaS REST API handling authenticated organization workspaces, billing webhooks, and persistent relational data.
3. **References loaded (Progressive Disclosure):** `authorization.md`, `api-security.md`, `authentication.md`, `query-quality.md`, `transactions-and-concurrency.md`, `security-testing.md`, and `assessment-reporting.md`. Excluded frontend DOM rules and distributed microservice rules (single modular Express service + PostgreSQL).

---

## Step 2: Investigation & Findings

### Outcome: `FAIL`
Two confirmed `High` findings block release (`QE-001`, `QE-002`), alongside one `Medium` concurrency gap and honest deployment-dependent verification limits.

### [QE-001] Missing tenant isolation on project attachment download
- **Domain:** Authorization (`API1:2023` / `CWE-639`)
- **Severity:** `High` | **Confidence:** `Confirmed` | **Status:** `Open`
- **Location:** `src/routes/attachments.ts#L28-L44` (`GET /api/attachments/:id`)
- **Evidence:** Route uses `requireAuth` middleware, then runs `prisma.attachment.findUnique({ where: { id: req.params.id } })` without checking `project.organizationId === req.user.organizationId` before returning a signed download URL.
- **Technical Explanation:** `requireAuth` verifies user identity, not workspace ownership. While `GET /api/projects/:id` scopes queries by `req.user.organizationId`, the attachment route fetches directly by primary key ID, allowing any authenticated user in Organization B to fetch attachment URLs belonging to Organization A.
- **Impact:** Cross-tenant exposure of uploaded customer documents to any registered user guessing or enumerating attachment IDs.
- **Recommendation:** Scope the lookup through the parent project (`findFirst({ where: { id: req.params.id, project: { organizationId: req.user.organizationId } } })`), returning `404` when absent.
- **Verification:** Add a multi-tenant integration test in `tests/integration/attachments.test.ts` where User B (Org B) requests Org A's attachment ID and expects `404`.

### [QE-002] Billing webhook skips signature verification when secret env var is unset
- **Domain:** API Security / Error Handling (`A10:2025`)
- **Severity:** `High` | **Confidence:** `High confidence` *(source logic confirmed; production env config outside repo)* | **Status:** `Open`
- **Location:** `src/routes/webhooks.ts#L14-L23` (`POST /webhooks/stripe`)
- **Evidence:** Handler wraps `stripe.webhooks.constructEvent(...)` inside `if (process.env.STRIPE_WEBHOOK_SECRET) { ... }` and parses `req.body` directly via `JSON.parse` in the `else` branch.
- **Technical Explanation:** Failing open when configuration is missing means any misconfigured staging or production environment silently accepts forged unauthenticated billing events (upgrading plans or marking invoices paid).
- **Impact:** Potential billing bypass if `STRIPE_WEBHOOK_SECRET` is omitted or misspelled in deployment config.
- **Recommendation:** Require `STRIPE_WEBHOOK_SECRET` at startup (or fail closed with `500` inside the webhook route if absent) and ensure `express.raw({ type: "application/json" })` feeds unparsed bytes into `constructEvent`.
- **Verification:** Add integration test verifying missing secret rejects requests (fails closed) and invalid signature returns `400`/`401`.

### [QE-003] Non-atomic seat-limit check during member invitation
- **Domain:** Database Concurrency (`CWE-362`)
- **Severity:** `Medium` | **Confidence:** `Confirmed` | **Status:** `Open`
- **Location:** `src/services/invitations.ts#L40-L61` (`inviteMember`)
- **Evidence:** Code counts active members (`count(...)`), checks `count < plan.maxSeats`, and inserts an invitation row in a separate query without transaction locking.
- **Technical Explanation:** Concurrent invite requests can both observe `count = 4` on a 5-seat plan and both insert, exceeding the seat limit.
- **Recommendation:** Wrap seat count + insert inside `prisma.$transaction` locking the parent organization row (`SELECT ... FOR UPDATE`), and add a concurrency test.

---

## Step 3: Positive Engineering Observations

- All database queries use parameterized Prisma methods (zero `$queryRawUnsafe` calls).
- Password hashing uses `argon2` (`argon2id`) with default secure memory/time costs, and `PATCH /api/me` parses inputs through strict Zod schemas stripping unknown fields.
- Existing `tests/integration/projects.test.ts` isolates each test via per-test database truncation and asserts actual DB state.

---

## Step 4: Scope Limitations & Deployment-Dependent Gaps

Because infrastructure manifests and live environment settings are outside this repository, the following cannot be verified from source code and must be confirmed by operations before launch:
- Reverse-proxy/CDN TLS configuration, HSTS, and edge rate limiting.
- Whether `STRIPE_WEBHOOK_SECRET` and `DATABASE_URL` use distinct, non-shared production secrets with rotation policies.
- Automated PostgreSQL backup scheduling and **periodic restoration verification**.
