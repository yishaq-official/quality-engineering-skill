# Authentication and Identity Management

## Purpose and Scope

Authentication establishes **who an actor is**; it does **not** establish **what that actor is allowed to do** (which belongs to [authorization.md](./authorization.md)). Flaws in password storage, session lifecycles, token validation, recovery flows, or brute-force defenses can allow account takeover regardless of how strong downstream access control is.

---

## Core Authentication Domains

### 1. Password Storage and Verification
Passwords must never be stored in plaintext, reversible encryption, or fast unsalted/salted hashes (MD5, SHA-1, SHA-256). Use a memory-hard password hashing function with a unique per-password cryptographic salt (handled automatically by standard libraries):

- **Preferred — Argon2id:** Per the OWASP Password Storage Cheat Sheet, recommended minimum baselines include **19 MiB memory (19,456 KiB), 2 iterations, parallelism 1** (or equivalent memory/iteration trade-offs such as 46 MiB / 1 / 1 or 12 MiB / 3 / 1), tuned upward to target server latency budgets.
- **Established alternatives — `scrypt` or `bcrypt`:** Acceptable when Argon2id is unavailable in the runtime/platform (remember `bcrypt`'s 72-byte input truncation limit and pre-hashing/length constraints).
- **Verification:** Use the library's constant-time verification API and upgrade weak legacy hashes transparently on successful login.

### 2. Session Management and Cookie Security
For cookie-based sessions:
- Generate session identifiers from a Cryptographically Secure Pseudorandom Number Generator (CSPRNG) with sufficient entropy; never embed predictable user IDs or timestamps.
- **Session rotation / fixation defense:** Always regenerate the session ID upon login, logout, and privilege changes (e.g., MFA step-up or password reset).
- **Server-side invalidation:** Enforce idle and absolute expirations, and actually revoke/delete server-side session state on logout and password change.
- **Cookie attributes:**
  - `HttpOnly`: Prevents client-side JavaScript (`document.cookie`) from reading session cookies (mitigates XSS token theft).
  - `Secure`: Restricts transmission to HTTPS (note local HTTP dev exceptions handled via environment config).
  - `SameSite`: `Lax` or `Strict` acts as **defense-in-depth** against cross-site cookie attachment, but is not complete CSRF protection on its own (it does not isolate sibling subdomains on the same registrable site, and `Lax` still sends cookies on top-level `GET` navigations—so `GET` endpoints must never perform state changes). Pair cookie sessions with explicit server-side CSRF defenses on state-changing routes (see [application-security.md](./application-security.md)).

### 3. Token-Based Authentication and JWT Pitfalls
Tokens (opaque bearer tokens or JWTs) require careful lifecycle management:
- **Remember:** JWT signing (JWS) provides integrity/authenticity, **not confidentiality**—anyone can Base64-decode a JWT payload unless encrypted (JWE). Never place secrets or sensitive PII inside standard JWT claims unnecessarily.
- **Common JWT flaws:**
  - Accepting `alg: "none"` or trusting the header's `alg` blindly (algorithm confusion, e.g., verifying an RS256 public key as an HS256 HMAC secret). Always pin allowed algorithms server-side.
  - Missing validation of `exp`, `nbf`, `iss`, and `aud` claims.
  - Weak HMAC signing secrets, human passphrases, or hardcoded fallback keys (`process.env.JWT_SECRET || "dev-secret"`). Symmetric HMAC (`HS256`) keys must be generated from a CSPRNG (at least 256 bits of cryptographic entropy—character length alone is not an entropy guarantee). Across separate services or IdP integrations, prefer asymmetric signing (`RS256` / `ES256` / `EdDSA`) verified via pinned public keys or JWKS so verifiers cannot forge tokens.
  - Long-lived access tokens with no refresh-token rotation or revocation strategy on logout/compromise.

### 4. Brute-Force, Credential Stuffing, and Account Enumeration
- Apply rate limiting, progressive delays, or bot/lockout protections to login, registration, MFA, and password-reset endpoints—careful that naive account lockouts don't enable trivial Denial of Service against known usernames.
- Return uniform error messages and consistent response behavior/timing across "unknown email" and "wrong password" on login and password recovery to reduce account enumeration.

### 5. Password Recovery, Activation, and MFA
- Reset/activation tokens must be single-use, high-entropy CSPRNG values, stored **hashed** (e.g., SHA-256 of a high-entropy token—fast hashing is safe *only* for high-entropy random tokens, never for user passwords or short 6-digit numeric codes) with short expiration (e.g., 15–60 minutes).
- If short numeric OTP/reset codes are used instead of long random tokens, enforce **per-account/per-code failed-attempt caps** (e.g., invalidating the code after 5 failed guesses)—IP-only rate limiting does not stop distributed brute-force across a long window.
- Invalidate active sessions upon password reset/change.
- Avoid trusting user-controlled `Host` headers when constructing reset links (Host header poisoning).

---

## How to Investigate Authentication in Existing Code

1. **Identify the identity mechanism:** Does the app use framework sessions (Django/Rails/NextAuth/Express-session), JWTs, OAuth/OIDC, or API keys? Evaluate *that* model rather than assuming JWTs everywhere.
2. **Trace registration, login, refresh, logout, and password reset:** Check hashing algorithm/cost, session rotation on login, cookie flags, token validation options, and whether logout/reset invalidates tokens/sessions server-side.
3. **Check library usage vs. custom crypto:** Prefer vetted standard libraries and framework middleware over hand-rolled token parsers or custom password schemes.

---

## Practical Example: JWT Algorithm Confusion & Hardcoded Fallback Secret

### Flawed Implementation (Node.js / `jsonwebtoken`)

```javascript
const SECRET = process.env.JWT_SECRET || "secret123";

function verifyAuth(req, res, next) {
  const token = req.headers.authorization?.split(" ")[1];
  if (!token) return res.status(401).end();

  // Missing explicit algorithms allowlist; weak fallback secret!
  req.user = jwt.verify(token, SECRET);
  next();
}
```

**Why it is flawed:**
1. If `JWT_SECRET` is missing in production, the app silently falls back to `"secret123"`, enabling trivial token forgery.
2. `jwt.verify` lacks `algorithms`, `issuer`, and `audience` constraints, and uncaught verification exceptions may trigger unhandled `500` errors instead of `401`.

### Improved Implementation (Node.js)

```javascript
// Provision JWT_SECRET_B64 from a CSPRNG (e.g., 32+ random bytes); byte checks guard configuration, not entropy.
// For multi-service or IdP-issued tokens, prefer asymmetric verification (RS256/ES256/EdDSA) with a pinned public key/JWKS.
const rawSecret = process.env.JWT_SECRET_B64;
const JWT_KEY = rawSecret ? Buffer.from(rawSecret, "base64") : null;
if (!JWT_KEY || JWT_KEY.length < 32) {
  throw new Error("JWT_SECRET_B64 must decode to at least 32 random bytes (256 bits)");
}

function verifyAuth(req, res, next) {
  const header = req.headers.authorization;
  if (!header?.startsWith("Bearer ")) {
    return res.status(401).json({ code: "UNAUTHORIZED" });
  }

  try {
    req.user = jwt.verify(header.slice(7), JWT_KEY, {
      algorithms: ["HS256"],
      issuer: process.env.JWT_ISSUER,
      audience: process.env.JWT_AUDIENCE,
    });
    return next();
  } catch {
    return res.status(401).json({ code: "INVALID_TOKEN" });
  }
}
```

**Why it is appropriate:** Fails fast at startup if the key is missing or below 256 decoded bytes (while documenting that actual key quality requires CSPRNG generation, or asymmetric JWKS/public-key verification when appropriate), pins `algorithms: ["HS256"]`, validates `issuer` and `audience`, and maps verification failures cleanly to `401`.

**How to verify:** Test startup failure when `JWT_SECRET_B64` is unset or under 32 decoded bytes, rejection of `alg: "none"` or RS256 tokens, expired tokens, wrong `iss`/`aud`, and valid tokens.

---

## Common False Positives

- **Flagging missing JWT logic in a session-cookie application:** Server-side sessions with `HttpOnly` cookies are often simpler and safer than JWTs for first-party web apps.
- **Flagging `Secure: false` gated behind `NODE_ENV !== "production"` (or explicit local-dev flag):** Local `http://localhost` development often requires omitting `Secure`; inspect whether production enforces `Secure: true`.
- **Demanding custom password hashing when using managed OIDC/OAuth (Auth0, Cognito, Google Sign-In) with no local passwords:** Evaluate the OIDC/state/PKCE/callback integration instead.

---

## Related References

- [authorization.md](./authorization.md) — Enforcing permissions after identity is verified.
- [encryption-and-data-protection.md](./encryption-and-data-protection.md) — Hashing vs. encryption distinctions and transport security.
- [secrets-management.md](./secrets-management.md) — Managing signing keys and OAuth secrets safely.
- [owasp-resources.md](../standards/owasp-resources.md) — ASVS v5.0.0 and Password Storage Cheat Sheet references.
- [application-security.md](./application-security.md) — CSRF defenses for cookie-authenticated endpoints.
- [transactions-and-concurrency.md](../database/transactions-and-concurrency.md) — Atomic single-use token/code redemption under concurrent replay.
- [security-testing.md](../testing/security-testing.md) — Verifying auth, session invalidation, and brute-force guards.
