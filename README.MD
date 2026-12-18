# Quality Engineering Agent Skill

**Quality Engineering Agent** (`quality-engineering`) is a reusable, context-aware AI Agent Skill designed to bring the engineering judgment, security mindset, and verification discipline of a **Senior Software Quality Engineer** to AI coding agents.

Rather than running static, mechanical checklists, it equips agents to understand project context, trace real execution paths and trust boundaries, weigh architectural trade-offs, identify genuine risks with supporting evidence, guide minimal-regression remediation, and verify fixes throughout the software development lifecycle.

---

## Why This Skill Exists

Most automated code checks and generic review prompts fall into one of two traps: they either miss systemic design and security flaws, or they flood developers with noisy false positives and premature architectural complexity.

**Quality Engineering Agent** takes a reasoning-first approach:

- **Reasoning over checklists** — Evaluates *why* a practice matters in context rather than enforcing arbitrary rules.
- **Context before judgment** — Accounts for stack, framework defaults, application scale, and data sensitivity before making recommendations.
- **Security by design** — Treats authentication, authorization, data protection, and boundary enforcement as core implementation concerns.
- **Evidence-based findings** — Separates confirmed defects from suspected risks and unverified deployment assumptions.
- **Simplicity over overengineering** — Recommends proportionate solutions and avoids unnecessary distributed infrastructure or abstractions.
- **Continuous verification** — Supports assessment, remediation, and post-fix verification as an iterative engineering cycle.

---

## Core Capabilities

- **Implementation Assessment** — Evaluates correctness, architecture, error handling, input/output validation, authentication and access control, database integrity, APIs, dependencies, testing, performance, and reliability.
- **Implementation Guidance** — Provides proportionate advice during active development on edge cases, security controls, validation strategies, and testing without turning routine tasks into full audits.
- **Code Review** — Inspects surrounding components, data flows, and trust boundaries to distinguish genuine weaknesses from acceptable engineering trade-offs and built-in framework protections.
- **Remediation Assistance** — Explains root causes and real-world impact, recommends minimal compatible corrections, and highlights potential regression risks.
- **Fix Verification** — Re-inspects modified implementations and tests to confirm that issues are resolved without introducing new defects.

---

## Engineering Domains

The skill spans modular reference domains loaded selectively based on project relevance:

| Domain Group | Areas Covered |
| :--- | :--- |
| **Engineering Foundations** | Clean Code, pragmatic SOLID principles, modularity, cohesion and coupling, KISS/YAGNI, technical debt |
| **Application Architecture** | Monolithic vs. distributed trade-offs, API design, frontend and backend quality, proportional complexity |
| **Identity & Access Control** | Authentication lifecycles, password hashing, session and token security, MFA, RBAC/ABAC, resource ownership, multi-tenant isolation |
| **Application & API Security** | OWASP Top 10:2025 / ASVS v5.0 / API Security Top 10, injection, XSS, CSRF, SSRF, path traversal, rate limiting, webhooks, idempotency |
| **Data & Secrets Protection** | Encryption in transit and at rest, key management, PII minimization, secret management, credential rotation, configuration hardening |
| **Database & Data Integrity** | Relational (SQL) and non-relational (MongoDB, DynamoDB, Redis) modeling, constraints, indexing, query safety/efficiency, transactions, concurrency |
| **Testing & Verification** | Unit, integration, E2E, regression, boundary, and security testing focused on meaningful behavioral evidence |
| **Reliability & Performance** | Complexity analysis, resource management, async/concurrency, background jobs, fault tolerance, observability, disaster recovery |
| **Supply Chain Security** | Dependency auditing, lockfiles, transitive risk, SBOM awareness, compatibility-safe upgrades |

---

## Reasoning & Reporting Model

### Context-Aware Progressive Disclosure
To keep agent context focused and efficient, the skill discovers project characteristics first and loads only the domain knowledge relevant to the task at hand—avoiding irrelevant recommendations (such as backend scaling advice for a static frontend or distributed caching for a small monolith).

### Risk & Confidence Separation
Findings separate **Severity** (contextual risk) from **Confidence** (strength of evidence):
- **Severity:** `Critical`, `High`, `Medium`, `Low`, `Informational`
- **Confidence:** `Confirmed`, `High confidence`, `Moderate confidence`, `Low confidence`

### Assessment Outcomes
Formal evaluations conclude with clear, scope-bound outcomes:
- **`PASS`** — No blocking issues identified within the assessed scope.
- **`PASS WITH WARNINGS`** — No blocking issues, though relevant improvements or lower-priority issues remain.
- **`FAIL`** — One or more Critical or High issues require remediation.
- **`INCOMPLETE`** — Missing evidence, deployment context, or verification tools prevent a reliable conclusion.

---

## Skill Structure

```text
.
├── plugin.json                     # Antigravity plugin manifest (optional bundle metadata)
├── scripts/
│   └── validate.py                 # Structural, frontmatter, link, and count validation check
└── skills/
    └── quality-engineering/        # Portable Agent Skill (compatible with SKILL.md-based agents)
        ├── SKILL.md                # Core agent identity, guardrails, workflow, and progressive disclosure routing
        ├── references/             # 45 modular guides across architecture, engineering, security, DB, testing, reliability, assessment & standards
        ├── templates/              # Reusable quality assessment, finding, and remediation verification templates
        └── examples/               # Worked examples of evidence-based reasoning, false-positive handling, and context adaptation
```

- **Portable skill:** `skills/quality-engineering/` works standalone with any `SKILL.md`-compatible agent.
- **Antigravity plugin metadata:** [plugin.json](./plugin.json) packages `skills/quality-engineering/` as an Antigravity plugin.
- **Entrypoint:** [skills/quality-engineering/SKILL.md](./skills/quality-engineering/SKILL.md)
- **Repository check:** Run `python3 scripts/validate.py` to verify frontmatter, links, `plugin.json`, and documentation counts.

---

## Getting Started

### Install with Skills CLI (Recommended)

Works across supported AI coding agents (`Antigravity`, `Claude Code`, `Codex`, `Cursor`, `Gemini CLI`, etc.):

```bash
npx skills add yishaq-official/quality-engineering-skill
```

### Install as an Antigravity Plugin or Local Skill

- **As an Antigravity plugin:** Clone this repository into your plugins directory (e.g., `~/.gemini/config/plugins/quality-engineering/` or `.agents/plugins/quality-engineering/`) or register its path in `plugins.json`—the root [plugin.json](./plugin.json) exposes `skills/quality-engineering/` automatically.
- **As a standalone skill:** Copy or symlink `skills/quality-engineering/` into `.agents/skills/quality-engineering/` (workspace) or `~/.gemini/config/skills/quality-engineering/` (user-global).

Once installed, the agent activates `quality-engineering` automatically when asked to review code, assess architecture or security, design tests, investigate reliability risks, or verify fixes—loading only the reference modules relevant to the codebase.

---

## Authoritative Foundations

Technical guidance in this skill is grounded in established, verifiable standards and official documentation, including:
- **OWASP** — Application Security Verification Standard (ASVS v5.0.0), OWASP Top 10:2025, API Security Top 10 (2023), Cheat Sheet Series
- **NIST** — Cybersecurity Framework (CSF 2.0), Secure Software Development Framework (SP 800-218)
- **Vulnerability & Risk Standards** — Common Weakness Enumeration (CWE), Common Vulnerability Scoring System (CVSS v4.0)
- **Specifications & Official Docs** — Relevant RFCs (including RFC 9110, RFC 9457, RFC 9700) and official language, framework, database, and testing documentation
