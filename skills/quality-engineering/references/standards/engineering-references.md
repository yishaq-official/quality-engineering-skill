# Authoritative Engineering References

> **Last Verified:** 2026-12 — Re-verify version-sensitive claims against official specifications before major skill updates or releases.

## Purpose and Scope

High-judgment quality engineering relies on **primary, authoritative technical documentation** rather than outdated blog posts, folk wisdom, or unverifiable folklore. This guide records the hierarchy of engineering references to consult when verifying language, protocol, database, and design guidance.

---

## Source Hierarchy (Most Authoritative First)

1. **Formal Protocol & Web Specifications (RFCs, W3C, WHATWG)**
   - HTTP semantics and caching: RFC 9110 / RFC 9111
   - Problem Details for HTTP APIs: RFC 9457
   - JSON Web Tokens (JWT) & JOSE: RFC 7519 / RFC 8725 (JWT Best Current Practices)
   - OAuth 2.0 / Security Best Current Practice / PKCE: RFC 6749, RFC 7636, RFC 9700
   - CORS & Fetch standards: WHATWG Fetch Standard
2. **Official Language and Runtime Documentation**
   - Python Standard Library & PEPs, Node.js official docs, Go language spec & standard library (`crypto/*`, `net/http`, `database/sql`), Rust stdlib & security advisories, MDN Web Docs (browser APIs, CSP, cookies, DOM security).
3. **Official Framework Documentation**
   - Framework-specific security guides (Django Security, React/Next.js security & data fetching, Express production best practices, FastAPI security, Spring Security, Rails Security Guide). Always verify behavior against the **installed major version** in the project's manifest/lockfile.
4. **Official Database Documentation**
   - PostgreSQL, MySQL, SQLite, Redis, MongoDB official docs for transaction isolation levels, locking behavior, index types, connection pooling, and parameterized drivers.
5. **Official Testing Framework Documentation**
   - Pytest, Vitest/Jest, Playwright, Cypress, Go `testing` package docs for fixture isolation, async handling, and deterministic assertions.
6. **Established Software Engineering Literature**
   - Foundational concepts from clean design, refactoring, architecture, and distributed systems engineering (applied pragmatically, never dogmatically).

---

## Technical Verification Rules

- **Version check first:** Before citing framework defaults (e.g., whether a framework enables CSRF, strict CSP, or auto-escaping by default, or how a library validates JWTs), verify against the version declared in `package.json`, `pyproject.toml`, `go.mod`, or lockfiles.
- **No fabricated citations:** If exact RFC numbers, API flags, or version-specific behaviors cannot be confirmed from project files or verified documentation, state only what is verified and mark any gap honestly.
- **Prefer primary docs over hearsay:** Common myths (e.g., "REST requires `/v1/` in every URL", "always use Redis for sessions", "100% unit test coverage prevents bugs") must be replaced with evidence-based engineering trade-offs.

---

## Related References

- [owasp-resources.md](./owasp-resources.md) — Application and API security standards.
- [nist-resources.md](./nist-resources.md) — SDLC, identity, and supply-chain frameworks.
- [cwe-resources.md](./cwe-resources.md) — Weakness and severity taxonomies.
- [software-engineering-principles.md](../engineering-foundations/software-engineering-principles.md) — Foundational engineering principles applied in context.
