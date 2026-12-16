# Quality Engineering Agent Skill

**Quality Engineering Agent** (`quality-engineering`) is a reusable, context-aware AI Agent Skill designed to elevate AI coding agents from surface-level syntax reviewers into disciplined, security-conscious **Senior Software Quality Engineers**.

Rather than executing rigid, mechanical checklists, this skill equips agents with structured engineering knowledge, investigative reasoning, risk-based prioritization, and verification workflows so they can evaluate real-world software implementations, guide new development, assist with minimal-regression remediation, and verify fixes across the software development lifecycle.

> **Project Status:** Specification & foundation phase. This repository currently defines the architecture, knowledge domains, reasoning workflows, and validation criteria for building the `quality-engineering` skill incrementally.

---

## Core Philosophy

Every part of the skill is governed by ten foundational principles:

1. **Reasoning over checklists** — Understand *why* an engineering practice matters and evaluate actual trade-offs rather than blindly enforcing rules.
2. **Context before judgment** — Inspect the project's stack, architecture, scale, data sensitivity, and runtime assumptions before evaluating it.
3. **Security by design** — Treat security as an integral part of implementation rather than a final-stage afterthought.
4. **Evidence-based findings** — Ground every reported issue in observed code, configuration, or test evidence; separate confirmed defects from suspected risks.
5. **Risk-based prioritization** — Rank issues by real impact, likelihood, exposure, and existing mitigating controls—not by generic vulnerability names.
6. **Appropriate engineering** — Recommend practices proportional to the system's complexity and requirements.
7. **Simplicity over overengineering** — Never recommend distributed infrastructure, extra dependencies, or heavy abstractions without demonstrated need.
8. **Correctness over appearance** — Prioritize functional correctness, security, and data integrity over superficial stylistic polish.
9. **Continuous quality improvement** — Support assessment, remediation, and post-fix verification as an iterative cycle.
10. **Technology awareness** — Account for framework defaults, built-in protections, and language idioms rather than imposing one-size-fits-all patterns.

---

## Key Capabilities & Responsibilities

The skill enables an AI agent to operate across five complementary modes proportionate to the user's request:

- **Implementation Assessment** — Evaluate existing codebases across correctness, structure, error handling, validation, authentication/authorization, database usage, APIs, dependencies, testing, performance, and reliability.
- **Implementation Guidance** — Advise developers during feature design and coding on edge cases, validation, security requirements, testing strategies, and architectural trade-offs without turning small tasks into full audits.
- **Code Review** — Trace inputs, data flows, and trust boundaries across surrounding components to uncover genuine defects, authorization gaps, and missing test coverage.
- **Remediation Assistance** — Explain root causes and real-world impact, propose minimal compatible fixes, flag regression risks, and define verification steps.
- **Continuous Verification** — Re-inspect modified code and tests after fixes to confirm resolution without assuming a single pass guarantees permanent security or correctness.

---

## Scope of Engineering Knowledge

Technical knowledge is organized into 14 modular reference domains used selectively based on project relevance:

| Category | Domains Covered |
| :--- | :--- |
| **Engineering Foundations** | Clean Code, SOLID (applied pragmatically), modularity, cohesion/coupling, KISS/YAGNI, technical debt, appropriate design patterns |
| **Identity & Access** | Authentication lifecycles, password hashing (e.g., Argon2id, bcrypt), sessions/cookies, tokens/JWT pitfalls, MFA, RBAC/ABAC, resource ownership, IDOR/BOLA, multi-tenant isolation |
| **Application & API Security** | OWASP Top 10 / ASVS / API Security Top 10, injection, XSS, CSRF, SSRF, deserialization, path traversal, CORS/CSP/headers, rate limiting, webhooks, idempotency, mass assignment |
| **Data & Secrets** | TLS/HTTPS in transit, encryption at rest & key management, PII/data minimization, secret managers vs. env vars, credential rotation, git/log exposure |
| **Database & Integrity** | Schema normalization/denormalization, constraints, indexing, parameterized queries, N+1 avoidance, transactions, isolation levels, race conditions, deadlocks, safe migrations |
| **Testing & Verification** | Unit, integration, E2E, regression, negative/boundary, and security testing; test isolation, determinism, and meaningful behavioral evidence over arbitrary coverage targets |
| **Reliability & Performance** | Complexity & bottleneck analysis, connection pooling, caching discipline, async/concurrency, circuit breakers, timeouts, structured observability, disaster recovery (RPO/RTO, restore testing) |
| **Supply Chain** | Dependency auditing, lockfiles, transitive risk, SBOMs, provenance, and safe, compatibility-aware upgrades |

---

## Context-Aware Reasoning & Progressive Disclosure

To avoid bloated context windows and irrelevant recommendations, the skill uses **progressive disclosure**:

1. **Project Context Discovery & Classification** — Inspect existing manifests, configs, and code to determine application type (frontend, backend, full-stack, API, monolith, distributed, etc.) and framework-provided protections before asking unnecessary questions.
2. **Applicability Filtering** — Load only the reference modules relevant to the task and architecture (e.g., evaluating a small frontend form loads frontend quality, input/output handling, and testing—not distributed systems or database locking).
3. **Flexible 9-Stage Workflow**:
   - **Stage 1:** Understand the task and requested scope
   - **Stage 2:** Investigate implementation, data flows, and surrounding context
   - **Stage 3:** Load applicable domain knowledge
   - **Stage 4:** Reason about correctness, boundaries, failure handling, and complexity
   - **Stage 5:** Validate findings with evidence and non-destructive tools
   - **Stage 6:** Prioritize risks by contextual impact and likelihood
   - **Stage 7:** Communicate clearly (confirmed vs. suspected vs. unverified)
   - **Stage 8:** Support minimal, compatible remediation
   - **Stage 9:** Verify corrections and check for regressions

---

## Finding Model & Assessment Outcomes

Findings strictly separate **Severity** (contextual risk) from **Confidence** (strength of evidence):

- **Severity Levels:** `Critical`, `High`, `Medium`, `Low`, `Informational`
- **Confidence Levels:** `Confirmed`, `High confidence`, `Moderate confidence`, `Low confidence`
- **Structured Finding Fields:** Finding ID, Title, Domain, Severity, Confidence, Status, Affected Location, Evidence, Technical Explanation, Potential Impact, Recommended Correction, and Verification Approach.

Formal assessments conclude with one of four outcomes, always accompanied by explicit scope and verification limitations:

- **`PASS`** — No blocking issues identified within the assessed scope *(not a blanket guarantee of production security)*.
- **`PASS WITH WARNINGS`** — No blocking issues, though relevant improvements or lower-priority weaknesses remain.
- **`FAIL`** — One or more Critical or High issues require remediation.
- **`INCOMPLETE`** — Insufficient evidence, missing deployment configuration, or unavailable tools prevent a reliable conclusion.

---

## Behavioral Guardrails

- **No checklist-driven output:** Every finding must trace actual execution paths and explain *why* a mechanism creates or prevents risk.
- **No premature overengineering:** Never prescribe microservices, Kubernetes, Redis, message queues, or distributed caching unless justified by real requirements.
- **No false positives:** Recognize framework-provided CSRF, ORM parameterization, and middleware protections; never fabricate missing controls without inspecting the codebase.
- **Safe tool usage:** Prefer read-only inspection first, never expose secret values in reports, and avoid destructive testing without explicit authorization.
- **Honest uncertainty:** Clearly distinguish source-code-verifiable controls from deployment-dependent assumptions (e.g., live TLS config, backup restoration, runtime alerting).

---

## Target Skill Architecture

The skill separates core agent instructions from deep technical references, reporting templates, and reasoning examples:

```text
quality-engineering/
├── SKILL.md                                  # Core identity, rules, workflow & progressive disclosure guide
├── references/
│   ├── engineering-foundations/              # Principles, clean code, SOLID & patterns, technical debt
│   ├── security/                             # Foundations, authN, authZ, AppSec, crypto, secrets, API, supply chain, config
│   ├── database/                             # Schema design, data integrity, query quality, transactions & concurrency
│   ├── testing/                              # Fundamentals, unit/integration, E2E/regression, security, quality & coverage
│   ├── reliability-and-performance/          # Error handling, performance, scalability, background jobs, resilience, DR, observability
│   ├── architecture/                         # App architecture, API design, frontend, backend, distributed systems
│   ├── assessment/                           # Context discovery, investigation, risk, severity/confidence, findings, remediation, reporting
│   └── standards/                            # OWASP, NIST, CWE, and engineering reference mappings
├── templates/
│   ├── quality-assessment-report.md
│   ├── finding-report.md
│   └── remediation-report.md
└── examples/
    ├── good-assessment.md
    ├── false-positive-handling.md
    └── context-aware-reasoning.md
```

---

## Implementation Roadmap & Validation

The skill is planned to be built and verified incrementally across seven phases:

1. **Phase 1 — Foundation:** Directory structure and core `SKILL.md` (identity, philosophy, workflow, progressive disclosure, finding model).
2. **Phase 2 — Engineering Foundations:** Core software engineering and maintainability references.
3. **Phase 3 — Security Knowledge:** Security references verified against authoritative standards.
4. **Phase 4 — Implementation Quality:** Database, testing, architecture, reliability, and performance references with cross-references to avoid duplication.
5. **Phase 5 — Assessment Intelligence:** Investigation, context discovery, risk reasoning, remediation, and verification methodology.
6. **Phase 6 — Templates & Examples:** Report formats and realistic worked examples demonstrating evidence-based reasoning and false-positive avoidance.
7. **Phase 7 — Validation:** Structural checks and scenario-based behavioral testing covering:
   - *Simple frontend apps* (no irrelevant backend demands)
   - *Full-stack apps with auth* (end-to-end boundary & DB tracing)
   - *Multi-tenant systems* (strict tenant isolation & object-level checks)
   - *Framework-protected apps* (verifying built-in protections rather than demanding custom ones)
   - *Small feature changes* (focused regression review instead of full audit)
   - *Missing deployment evidence* (honest reporting of unverified runtime/infra controls)
   - *Overengineering detection* (identifying unnecessary complexity)
   - *Remediation verification* (confirming fixes and checking for regressions)

---

## Authoritative Standards Referenced

Technical guidance in this skill is anchored to established, verifiable standards and official documentation, including:

- **OWASP** — Application Security Verification Standard (ASVS), OWASP Top 10, API Security Top 10, Cheat Sheet Series
- **NIST** — Cybersecurity Framework (CSF), Secure Software Development Framework (SSDF)
- **Vulnerability & Risk Taxonomies** — Common Weakness Enumeration (CWE), Common Vulnerability Scoring System (CVSS)
- **Specifications & Official Docs** — Relevant RFCs and official language, framework, database, and testing framework documentation
