# Example: Context-Aware Engineering Reasoning

This example contrasts three real-world contexts to show why the skill adapts recommendations proportionally rather than applying one heavyweight playbook everywhere.

---

## Scenario A: Small Static Frontend Portfolio / Marketing Site

**Observed Context:** Vite + React static site deployed to static hosting; contact form posts to a third-party form endpoint; zero user accounts, zero database, zero custom backend server.

**Appropriate Reasoning:**
- **Load:** `frontend-quality.md`, browser/XSS/URL portions of `application-security.md`, `dependency-and-supply-chain-security.md`.
- **Focus on real risks:** Ensure third-party form endpoints use HTTPS, check no private keys sit in `VITE_*` env vars, check external `<a target="_blank">` links use safe protocols/attributes where needed, verify `package-lock.json` is committed, and verify accessible form labels/error states.
- **Explicitly avoid:** Do **not** complain about missing SQL parameterization, missing RBAC, missing rate-limiters, missing Redis sessions, or missing backend backup restore tests—those components do not exist in this architecture.

---

## Scenario B: Overengineered Internal CRUD Tool

**Observed Context:** Internal team tool (~15 daily active users) managing equipment inventory. Currently split across 3 separate microservices, Kafka event bus, Redis cache, and 18 Kubernetes YAML manifests—with shared database credentials and 400 lines of broken eventual-consistency sync code causing stale inventory bugs.

**Appropriate Reasoning:**
- **Load:** `application-architecture.md`, `distributed-systems.md`, `software-engineering-principles.md`, `technical-debt.md`.
- **Diagnosis:** Classic **premature distribution / overengineering**. The operational complexity, dual-write sync bugs, and cross-service deployment coupling vastly exceed the domain's actual throughput and team size.
- **Proportional Recommendation:** Do not recommend adding a Saga orchestrator or distributed tracing on top of the mess. Recommend consolidating into a single modular monolith backed by one relational database using simple ACID transactions (`UPDATE ... WHERE quantity >= ?`), removing Kafka and Redis unless a concrete measured requirement emerges.

---

## Scenario C: Production Payment & Webhook Service

**Observed Context:** Public fintech API processing customer payouts and receiving asynchronous bank settlement webhooks (`POST /webhooks/bank`), storing financial ledger balances in PostgreSQL.

**Appropriate Reasoning:**
- **Load:** `api-security.md`, `transactions-and-concurrency.md`, `data-integrity.md`, `resilience-and-fault-tolerance.md`, `security-testing.md`.
- **Why strict controls ARE justified here:**
  - Raw-body HMAC signature verification + timestamp replay protection + event-ID deduplication are **mandatory**, not optional ceremony.
  - Ledger balances must use integer minor units (`BIGINT` cents) + `CHECK (balance_cents >= 0)` + atomic conditional updates or transactional locks (with `40001` retry handling if using `Repeatable Read`/`Serializable`).
  - Outbound bank API calls require bounded timeouts and `Idempotency-Key` headers on retries.
  - Concurrency and negative authorization tests provide high-value evidence of correctness.

---

## Key Takeaway

The exact same engineer who tells Scenario B *"drop Kafka and use one Postgres transaction"* tells Scenario C *"enforce idempotent outbox/webhook replay protection and transactional balance invariants."* **Context—not dogma—determines engineering rigor.**
