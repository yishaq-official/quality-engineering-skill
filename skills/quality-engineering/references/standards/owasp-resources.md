# OWASP Resources

> **Last Verified:** 2026-12 — Re-verify version-sensitive claims against the linked official sources before major skill updates or releases.

## Purpose and How to Use OWASP Standards

OWASP provides foundational, peer-reviewed application security references. Use them to **ground technical reasoning and verify specific mitigations**—never as a mechanical checklist where every item is demanded regardless of project context.

Always distinguish **normative verification baselines** (such as OWASP ASVS requirements applicable to an application's risk level) from **awareness lists** (such as the Top 10 risk categories) and **implementation cheat sheets**.

---

## Core OWASP Standards and Projects

### 1. OWASP Top 10:2025 (Web Application Security Risks)
A high-level awareness taxonomy of the ten most critical web application risk areas:

- **A01:2025 – Broken Access Control** (includes SSRF)
- **A02:2025 – Security Misconfiguration**
- **A03:2025 – Software Supply Chain Failures**
- **A04:2025 – Cryptographic Failures**
- **A05:2025 – Injection**
- **A06:2025 – Insecure Design**
- **A07:2025 – Authentication Failures**
- **A08:2025 – Software or Data Integrity Failures**
- **A09:2025 – Security Logging and Alerting Failures**
- **A10:2025 – Mishandling of Exceptional Conditions** (failing safe vs. failing open)

*Reference:* https://owasp.org/Top10/

### 2. OWASP Application Security Verification Standard (ASVS) — v5.0.0
**ASVS v5.0.0** (released May 2025; succeeding v4.0.3) provides concrete, testable security requirements across architecture, authentication, session management, access control, validation/encoding, cryptography, error handling, data protection, communication, and APIs—organized into assurance levels proportional to application criticality.

- Use ASVS when determining **concrete verification criteria** for an assessment (e.g., session rotation, password hashing, access control enforcement).
*Reference:* https://owasp.org/www-project-application-security-verification-standard/

### 3. OWASP API Security Top 10 — 2023
Focuses specifically on risks inherent to API architectures:

- **API1:2023** Broken Object Level Authorization (BOLA)
- **API2:2023** Broken Authentication
- **API3:2023** Broken Object Property Level Authorization (mass assignment & excessive data exposure)
- **API4:2023** Unrestricted Resource Consumption
- **API5:2023** Broken Function Level Authorization (BFLA)
- **API6:2023** Unrestricted Access to Sensitive Business Flows
- **API7:2023** Server Side Request Forgery (SSRF)
- **API8:2023** Security Misconfiguration
- **API9:2023** Improper Inventory Management
- **API10:2023** Unsafe Consumption of APIs

*Reference:* https://owasp.org/API-Security/

### 4. OWASP Cheat Sheet Series
Practical, implementation-level defensive guidance maintained for developers—valuable for verifying exact parameters and edge cases (e.g., Password Storage Cheat Sheet baseline for Argon2id: minimum 19 MiB memory, 2 iterations, 1 parallelism; Session Management; CSRF Prevention; XSS Prevention; SSRF Prevention; Secrets Management).

*Reference:* https://cheatsheetseries.owasp.org/

---

## Mapping to Skill Reference Modules

| OWASP Area | Skill Reference Module |
| :--- | :--- |
| Access Control (`A01:2025`, `API1:2023`, `API5:2023`) | [authorization.md](../security/authorization.md) |
| Authentication & Sessions (`A07:2025`, `API2:2023`) | [authentication.md](../security/authentication.md) |
| Injection, XSS, CSRF, SSRF (`A01:2025`, `A05:2025`, `API7:2023`) | [application-security.md](../security/application-security.md) |
| Cryptography & Data Protection (`A04:2025`) | [encryption-and-data-protection.md](../security/encryption-and-data-protection.md) |
| API Properties, Rate Limits, 3rd-Party APIs (`API3`, `API4`, `API6`, `API10`) | [api-security.md](../security/api-security.md) |
| Supply Chain (`A03:2025`) | [dependency-and-supply-chain-security.md](../security/dependency-and-supply-chain-security.md) |
| Configuration & Headers (`A02:2025`, `API8:2023`) | [secure-configuration.md](../security/secure-configuration.md) |
