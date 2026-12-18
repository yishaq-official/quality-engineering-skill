# NIST Resources

> **Last Verified:** 2026-12 — Re-verify version-sensitive claims against the linked official sources before major skill updates or releases.

## Purpose and Scope

NIST frameworks provide **lifecycle-level security governance, secure software development practices, and supply-chain risk guidance**. While OWASP focuses closely on application-level vulnerabilities and code/API verification, NIST frames how engineering practices fit into broader organizational and SDLC risk management.

---

## Core NIST Standards Relevant to Quality Engineering

### 1. NIST Secure Software Development Framework (SSDF) — SP 800-218
**NIST SP 800-218 (v1.1)** (with ongoing Rev. 1 updates and companion profile **SP 800-218A** for generative AI / foundation model workflows) defines fundamental secure software development practices grouped into four areas:

- **Prepare the Organization (PO):** Define security requirements, roles, toolchains, and criteria for software release checks.
- **Protect the Software (PW):** Protect code repositories, build environments, signing artifacts, and integrity of released software.
- **Produce Well-Secured Software (PS):** Design to meet security requirements, review/analyze source code, verify third-party components, test for vulnerabilities, and configure secure defaults.
- **Respond to Vulnerabilities (RS):** Identify, assess, and remediate vulnerabilities in released software and perform root-cause prevention.

*Reference:* https://csrc.nist.gov/projects/ssdf

### 2. NIST Cybersecurity Framework (CSF) — 2.0
**CSF 2.0** organizes organizational cybersecurity risk outcomes across six Functions: **Govern, Identify, Protect, Detect, Respond, and Recover**.

For application engineering assessments, CSF 2.0 is most relevant as an umbrella connecting:
- **Supply Chain Risk Management (Govern/Identify):** Tracking third-party dependencies and provenance.
- **Data Security & Access Control (Protect):** Protecting data at rest/transit and enforcing least privilege.
- **Continuous Monitoring & Logging (Detect):** Security logging, alerting, and anomaly visibility.
- **Resilience & Recovery (Recover):** Backup verification and restoration testing.

*Reference:* https://www.nist.gov/cyberframework

### 3. NIST Cryptographic & Password Guidance (Context Notes)
- **SP 800-63B** (Digital Identity Guidelines): Informs modern authentication practices such as rejecting arbitrary periodic password rotation without breach evidence, screening against breached/common password lists, supporting long passphrases, and prioritizing phishing-resistant MFA.
- **SP 800-57 / SP 800-175B**: Authoritative key management and approved cryptographic primitive lifecycle considerations.

---

## Practical Guidance for Assessments

- Distinguish **process/SDLC requirements** (e.g., SSDF build-pipeline hardening, release signing, organizational vulnerability response) from **code-level findings** visible in a repository.
- Do not fail a small single-developer application for lacking formal enterprise governance artifacts unless the assessment scope explicitly targets organizational compliance.
- Use NIST SSDF primarily when evaluating SDLC hygiene, dependency/build integrity ([dependency-and-supply-chain-security.md](../security/dependency-and-supply-chain-security.md)), and secure-by-default engineering posture ([security-foundations.md](../security/security-foundations.md)).
