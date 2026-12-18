# CWE and CVSS Resources

> **Last Verified:** 2026-12 — Re-verify version-sensitive claims against the linked official sources before major skill updates or releases.

## Purpose and Scope

**CWE (Common Weakness Enumeration)** classifies *root-cause software and architectural weaknesses*, while **CVSS (Common Vulnerability Scoring System)** provides a structured way to evaluate *vulnerability severity*. Used carefully, they bring precision to finding classification; used mechanically, they distort real-world project risk.

---

## 1. Common Weakness Enumeration (CWE)

Maintained by MITRE, CWE catalogs recurring weakness types (whereas a **CVE** identifies a specific disclosed instance in a product).

### High-Value CWEs Frequently Encountered in Application Reviews
- **Access Control & Auth:**
  - `CWE-284` / `CWE-862` / `CWE-863`: Improper / Missing / Incorrect Authorization
  - `CWE-639`: Authorization Bypass Through User-Controlled Key (IDOR / BOLA)
  - `CWE-287` / `CWE-384`: Improper Authentication / Session Fixation
  - `CWE-798`: Use of Hard-coded Credentials
- **Injection & Input/Path Handling:**
  - `CWE-79`: Cross-site Scripting (XSS)
  - `CWE-89`: SQL Injection
  - `CWE-78`: OS Command Injection
  - `CWE-22`: Path Traversal
  - `CWE-352`: Cross-Site Request Forgery (CSRF)
  - `CWE-918`: Server-Side Request Forgery (SSRF)
  - `CWE-502`: Deserialization of Untrusted Data
  - `CWE-601`: URL Redirection to Untrusted Site (Open Redirect)
- **Crypto, Errors & Concurrency:**
  - `CWE-327` / `CWE-916`: Broken/Risky Crypto Algorithm / Insufficiently Strong Password Hash
  - `CWE-209`: Generation of Error Message Containing Sensitive Information
  - `CWE-362`: Concurrent Execution Using Shared Resource with Improper Synchronization (Race Condition)

*Reference:* https://cwe.mitre.org/ (and MITRE CWE Top 25: https://cwe.mitre.org/top25/)

**Reasoning rule:** Never cite a CWE ID from memory unless certain of its exact meaning, and never substitute a CWE tag for a clear technical explanation of *how* the vulnerability manifests in the target codebase.

---

## 2. Common Vulnerability Scoring System (CVSS v4.0)

Maintained by **FIRST**, **CVSS v4.0** evaluates vulnerability severity using Base, Threat, and Environmental metric groups (denoted `CVSS-B`, `CVSS-BT`, `CVSS-BE`, `CVSS-BTE`). Key Base metrics include Attack Vector, Attack Complexity, Attack Requirements (`AT`), Privileges Required, User Interaction (`UI` — None, Passive, Active), and Vulnerable/Subsequent System Impact (`CIA`).

### Why Context Still Overrides Raw Base Scores
A generic CVSS Base score does **not** capture:
- Whether the vulnerable code path is actually reachable in this application.
- Whether upstream authentication, network isolation, or compensating controls mitigate exploitation.
- Whether the affected asset holds public catalog data or critical multi-tenant financial records.

In quality assessments, treat CVSS dimensions as **reasoning inputs** to contextual severity—not automated severity overrides.

*Reference:* https://www.first.org/cvss/

---

## Related References

- [security-foundations.md](../security/security-foundations.md) — Trust boundaries and contextual risk thinking.
- [application-security.md](../security/application-security.md) — Root-cause explanations and mitigations for common CWEs.
- [owasp-resources.md](./owasp-resources.md) — Complementary OWASP Top 10, ASVS, and API Top 10 classifications.
