# Security Foundations

## Purpose and Scope

Security foundations establish **how a quality engineer reasons about risk, trust boundaries, and defensive architecture** across an application. Treating security as an integrated design property—rather than an afterthought or a keyword scan—prevents both missed architectural flaws and noisy false positives.

---

## Core Security Principles

### 1. Trust Boundaries and Attack Surface
A **trust boundary** is any point where data or control crosses between zones with different privilege or trustworthiness (e.g., internet client -> API gateway, browser -> static host, external webhook -> worker, tenant A request -> shared database, untrusted file -> parser).

- **Attack surface** is the sum of exposed endpoints, inputs, integrations, protocols, and privileged operations reachable across trust boundaries.
- **Investigation rule:** Always locate the trust boundary first. Controls placed *behind* a boundary (e.g., server-side validation and authorization) protect the system; controls placed *outside* it (e.g., frontend form validation or disabled UI buttons) only improve UX.

### 2. Defense in Depth
No single control is infallible. Layered defenses ensure that if one control fails or is misconfigured, another limits blast radius (e.g., parameterized queries + least-privilege DB role + output encoding + Content Security Policy). Defense in depth must remain proportional: avoid redundant, conflicting security wrappers that add complexity without reducing real risk.

### 3. Least Privilege and Default-Deny
- Identities, tokens, database users, cloud roles, and internal services should hold only the minimum permissions required for their explicit purpose.
- Access checks and validation rules should **fail closed** (deny by default unless explicitly permitted) rather than failing open when an error, missing config, or edge case occurs (reflected in OWASP Top 10:2025 `A10:2025 – Mishandling of Exceptional Conditions`).

### 4. Equivalent Controls and Framework Defaults
Modern frameworks frequently provide built-in protections (CSRF middleware, automatic HTML escaping in React/Vue/Jinja2, ORM query parameterization). Never flag the absence of custom security code without verifying whether the framework's built-in mechanism is active and properly configured.

### 5. Source-Verifiable vs. Deployment-Dependent Controls
Distinguish clearly between what can be proven from source code and configuration files versus what requires live environment or infrastructure evidence:

- **Source-verifiable:** Password hashing algorithm, server-side authorization checks, parameterized queries, output escaping, cookie flags set in code, input validation schemas.
- **Deployment-dependent:** Live TLS certificate validity/ciphers at the reverse proxy/CDN, WAF rules, secret manager IAM policies in cloud accounts, production log retention, backup restoration success.

Never claim a deployment-dependent property is secure when only application source code is available.

---

## How to Investigate Security in a Codebase

1. **Model the assets and actors:** What sensitive data or capabilities exist (credentials, PII, payments, admin actions, tenant data), and who can interact with the system (anonymous, registered user, tenant member, admin, external webhook)?
2. **Map entry points and trust boundaries:** Locate routers, controllers, RPC handlers, message consumers, upload endpoints, and static/client entry points.
3. **Trace untrusted input to sensitive sinks:** Follow data from entry through validation, authorization, business logic, database queries, external HTTP calls, file paths, and rendered output.
4. **Verify failure behavior:** Inspect `catch`/error middleware and `else` branches to ensure exceptions fail closed without leaking internals or skipping checks.

---

## Practical Example: Fail-Open Exception Handling vs. Fail-Closed Boundary

### Flawed Implementation (Fail-Open Feature/Auth Check)

```python
def can_access_admin_panel(user, feature_client):
    try:
        if feature_client.is_enabled("strict_admin_acl", user_id=user.id):
            return user.role == "admin"
    except TimeoutError:
        # Fallback left over from testing allows access when config service times out!
        return True
    return user.role == "admin"
```

**Why it is flawed:** A transient network timeout to the feature-flag service flips the authorization decision to `True`, granting administrative access to non-admin users.

**How to investigate:** Inspect exception handlers and default values around security gates (auth middleware, rate limiters, signature verifiers, RBAC helpers).

### Improved Implementation (Fail-Closed Default)

```python
def can_access_admin_panel(user) -> bool:
    return user is not None and user.is_active and user.role == "admin"
```

*(If an external policy engine is genuinely required, any lookup error or timeout must explicitly return `False` / raise an authorization failure, never `True`.)*

**Why it is appropriate:** Authorization decisions depend only on verified server-side user state and fail closed (`False`) if preconditions aren't met.

**How to verify:** Test with inactive users, non-admin roles, `None` user, and (if an external policy service exists) simulated timeouts confirming denial (`403`).

---

## Common False Positives

- **Reporting theoretical risks in unreachable internal utilities as critical vulnerabilities:** Severity depends on exposure, exploitability, and existing controls.
- **Demanding enterprise security infrastructure (WAF, KMS, service mesh) for local CLI tools or static sites:** Evaluate controls relevant to the actual threat model.
- **Claiming "the application is completely secure":** Security assessment reduces and surfaces risk within a defined scope; it never proves the absence of all vulnerabilities.

---

## Related References

- [authentication.md](./authentication.md) — Verifying identity and managing sessions/tokens.
- [authorization.md](./authorization.md) — Enforcing access boundaries after identity is established.
- [application-security.md](./application-security.md) — Web/application vulnerability classes and mitigations.
- [owasp-resources.md](../standards/owasp-resources.md) — Authoritative OWASP standards and cheat sheets.
