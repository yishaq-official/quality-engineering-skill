# Quality Engineering Skill — Authoring Standards

This document defines the structural, formatting, and content standards for building the `quality-engineering` AI Agent Skill across Phases 1–7.

---

## 1. Platform Alignment (`agy-customizations`)

All files inside `quality-engineering/` must follow Antigravity skill packaging and progressive disclosure conventions:

- **Skill Root:** `quality-engineering/`
- **Entrypoint (`SKILL.md`, authored in Phase 5):**
  - Must begin with YAML frontmatter containing:
    - `name`: lowercase, hyphenated identifier (`quality-engineering`).
    - `description`: third-person statement clearly describing **what** the skill does and **when** an agent should activate it.
  - Must remain concise and act as the identity, workflow, guardrail, and progressive-disclosure routing hub—never embed bulky domain manuals directly in `SKILL.md`.
- **Relative Linking:**
  - All links from `SKILL.md` to `references/`, `templates/`, and `examples/` must use valid relative Markdown paths (e.g., `[authentication.md](./references/security/authentication.md)`).
  - Cross-references between reference files must use valid relative paths (e.g., `[query-quality.md](../database/query-quality.md)`).
  - Temporary `.gitkeep` files inside empty skeleton directories must be removed as each directory is populated in Phases 1–6.

---

## 2. Directory Layout

```text
quality-engineering/
├── SKILL.md                                  # Phase 5: Core identity, workflow & routing
├── references/
│   ├── engineering-foundations/              # Phase 1
│   ├── architecture/                         # Phase 1
│   ├── security/                             # Phase 2
│   ├── standards/                            # Phase 2
│   ├── database/                             # Phase 3
│   ├── testing/                              # Phase 3
│   ├── reliability-and-performance/          # Phase 3
│   └── assessment/                           # Phase 4
├── templates/                                # Phase 6
└── examples/                                 # Phase 6
```

---

## 3. Reasoning-First Reference Authoring Rules

Every reference document must teach an AI agent **how to reason and investigate**—not list static rules.

### Required Characteristics

1. **Mechanism & Rationale First:** Explain *how* the underlying mechanism works and *why* a failure or design choice matters in practice.
2. **Investigation Tactics:** Show how to inspect real codebases (tracing data flows, checking middleware/framework defaults, examining surrounding callers and configs) rather than pattern-matching isolated snippets.
3. **Applicability & Proportionality:** State explicitly *when* the topic applies, *when* it is unnecessary, and what acceptable lightweight alternatives exist.
4. **Framework & Stack Nuances:** Recognize built-in framework protections (e.g., ORM parameterization, framework CSRF tokens, session middleware) and warn against flagging their absence of custom reimplementations.
5. **False-Positive Boundaries:** Explicitly list common false alarms and how to rule them out with evidence before reporting.
6. **Practical Multi-Stack Examples (where relevant):** Pair a flawed implementation with *why* it fails, *how* to investigate it, a context-appropriate improvement, and *how* to verify the fix—without assuming a single language or framework.
7. **Flexible Structure:** Include only sections that add technical depth for that subject; do not force identical boilerplate headings onto every file.

### Anti-Patterns to Avoid

- Mechanical "must/never" checklists detached from context or risk.
- Prescribing distributed infrastructure (microservices, Kubernetes, Redis, queues) without demonstrated workload/architectural justification.
- Claiming absolute security, universal 100% coverage targets, or unverifiable runtime/deployment properties from source code alone.
- Duplicating content owned by another domain file (link to the owning reference instead).

---

## 4. Technical Accuracy & Citation Rules

- Anchor security and engineering guidance to authoritative, verifiable references (OWASP ASVS, OWASP Top 10, OWASP API Security Top 10, OWASP Cheat Sheet Series, NIST CSF/SSDF, CWE, CVSS, relevant RFCs, and official language/framework/database docs).
- Never invent citations, standard IDs, or version numbers.
- Specify standard/framework versions whenever behavior is version-dependent.
- Paraphrase and explain technical concepts in original prose; never copy copyrighted documentation verbatim.
- Distinguish normative security requirements from optional engineering recommendations, and clearly separate **source-code-verifiable** facts from **deployment-dependent** assumptions.

---

## 5. Domain Ownership & Cross-Reference Matrix

To prevent duplication and conflicting guidance across the 14 domains, each shared concept has one **Primary Owner**. Other modules may discuss how it interacts with their domain and must cross-link to the primary owner for deep guidance.

| Shared Concept | Primary Owner | Cross-Referencing Domains |
| :--- | :--- | :--- |
| **Clean code, SOLID, KISS/YAGNI, design pattern trade-offs** | `engineering-foundations/` (`solid-and-design-patterns.md`, `clean-code-and-maintainability.md`) | `architecture/*`, `assessment/reasoning-and-investigation.md` |
| **Monolith vs. distributed architecture proportionality** | `architecture/application-architecture.md` & `architecture/distributed-systems.md` | `reliability-and-performance/scalability-and-concurrency.md`, `assessment/risk-assessment.md` |
| **API structure, pagination, versioning, contract consistency** | `architecture/api-design.md` | `security/api-security.md`, `reliability-and-performance/performance-engineering.md` |
| **Authentication lifecycle, password hashing, sessions, JWT** | `security/authentication.md` | `security/encryption-and-data-protection.md`, `security/api-security.md` |
| **RBAC/ABAC, ownership, BOLA/IDOR, tenant isolation** | `security/authorization.md` | `security/api-security.md`, `database/query-quality.md` |
| **Injection, XSS, CSRF, SSRF, path traversal, input/output handling** | `security/application-security.md` | `architecture/frontend-quality.md`, `database/query-quality.md` |
| **Hashing vs. encryption vs. encoding, TLS, crypto at rest, PII** | `security/encryption-and-data-protection.md` | `security/authentication.md`, `security/secrets-management.md` |
| **Secret managers, rotation, env vars, git/log secret exposure** | `security/secrets-management.md` | `security/secure-configuration.md`, `reliability-and-performance/observability.md` |
| **Headers, CORS, CSP, runtime/env hardening** | `security/secure-configuration.md` | `security/application-security.md`, `architecture/frontend-quality.md` |
| **API rate limiting, webhooks, mass assignment, API idempotency abuse** | `security/api-security.md` | `architecture/api-design.md`, `reliability-and-performance/resilience-and-fault-tolerance.md` |
| **Schema constraints, indexing, N+1, query parameterization** | `database/database-design.md`, `database/data-integrity.md`, `database/query-quality.md` | `security/application-security.md`, `reliability-and-performance/performance-engineering.md` |
| **DB transactions, isolation levels, locks, deadlocks** | `database/transactions-and-concurrency.md` | `reliability-and-performance/scalability-and-concurrency.md`, `database/data-integrity.md` |
| **Testing pyramid, test isolation, coverage interpretation** | `testing/testing-fundamentals.md`, `testing/test-quality-and-coverage.md` | `testing/unit-and-integration-testing.md`, `testing/security-testing.md` |
| **Exception handling & safe error propagation** | `reliability-and-performance/error-handling.md` | `security/api-security.md`, `reliability-and-performance/observability.md` |
| **Retries, timeouts, circuit breakers, graceful degradation** | `reliability-and-performance/resilience-and-fault-tolerance.md` | `reliability-and-performance/background-processing.md`, `security/api-security.md` |
| **Context discovery, severity vs. confidence, remediation & verification** | `assessment/*` | `templates/*`, `examples/*` |
