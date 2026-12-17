# Secrets and Configuration Management

## Purpose and Scope

Secrets management protects **credentials, signing keys, encryption keys, OAuth client secrets, webhook secrets, and private API keys** across development, CI/CD, runtime, and logs.

A quality engineer must understand both **prevention** (keeping secrets out of source code, client bundles, and logs) and **incident remediation** (knowing that removing a leaked secret from the latest commit does *not* undo exposure in git history).

---

## Key Concepts and Real-World Risks

### 1. Environment Variables Are Necessary, Not Sufficient
Moving secrets out of source code into environment variables (`.env` locally, injected env in production) is the baseline—but environment variables alone have limits:
- Any child process, crash dump, diagnostic endpoint, or third-party dependency in the same process can read `process.env` / `os.environ`.
- `.env` files accidentally committed to git or bundled into Docker images leak credentials immediately.
- For sensitive production systems, managed secret stores (cloud secret managers, KMS, Vault) provide audit logs, scoped IAM access, and automated rotation.

### 2. Server-Side vs. Client-Side Exposure
Private API keys, database URLs, and signing secrets must **only** exist on trusted server/worker runtimes. Any variable prefixed with client-bundle prefixes (`NEXT_PUBLIC_`, `VITE_`, `REACT_APP_`) or compiled into mobile/desktop binaries is **public to end users**. (Note: deliberately public client identifiers like Stripe publishable keys or Firebase client config are expected to be public—verify *which* key is exposed before reporting.)

### 3. Secret Exposure in Logs and Error Output
- Never log `Authorization` headers, cookies, session IDs, passwords, full request bodies on auth endpoints, or full database connection strings (`postgres://user:password@host/...`).
- Redact sensitive headers and fields centrally in logger serializers and HTTP error reporters.

### 4. Git History Exposure: Detection vs. Remediation
If a real credential was ever committed to a git repository:
1. Deleting it in a new commit leaves the secret readable in git history (and possibly forks/CI logs).
2. **Revocation and rotation of the exposed credential** is the mandatory remediation; history rewriting (`git filter-repo`) is secondary cleanup, not a substitute for rotating a compromised key.
3. **Never reproduce full secret values in assessment reports or findings**—reference the file, line, and redacted prefix/type only.

### 5. Least Privilege and Environment Separation
- Development, staging, and production must never share database credentials, signing keys, or third-party payment/cloud keys.
- Service credentials (DB user, S3 bucket policy, API token) should grant only the specific operations required by that service.

---

## How to Investigate Secrets Management

1. **Check `.gitignore` and tracked config files:** Verify `.env`, `.env.local`, `*.pem`, `*.key`, and local credential files are ignored *and* not already tracked in git.
2. **Search for hardcoded credentials and dangerous fallbacks:** Inspect `SECRET`, `API_KEY`, `TOKEN`, `PASSWORD`, `PRIVATE_KEY`, and fallback defaults (`os.getenv("JWT_SECRET", "changeme")`).
3. **Inspect frontend/client builds and CI workflows:** Verify private keys aren't passed into frontend build args or printed in CI debug steps.
4. **Audit logging middleware and error handlers:** Check whether `req.headers`, `req.body`, or full error objects containing config/DB URLs are logged unredacted.

---

## Practical Example: Hardcoded Fallback & Unredacted Header Logging

### Flawed Implementation (Node.js)

```javascript
const STRIPE_KEY = process.env.STRIPE_SECRET_KEY || "sk_test_example_placeholder";

app.use((req, res, next) => {
  console.log("Incoming request:", { path: req.path, headers: req.headers, body: req.body });
  next();
});
```

**Why it is flawed:**
1. Silent fallback secret masks missing production configuration.
2. Logging raw `req.headers` and `req.body` writes `Authorization` bearer tokens, session cookies, and plaintext login passwords directly into log aggregators.

### Improved Implementation (Node.js)

```javascript
const STRIPE_KEY = process.env.STRIPE_SECRET_KEY;
if (!STRIPE_KEY) {
  throw new Error("STRIPE_SECRET_KEY environment variable is required");
}

const REDACTED_HEADERS = new Set(["authorization", "cookie", "x-api-key"]);

function sanitizeHeaders(headers) {
  return Object.fromEntries(
    Object.entries(headers).map(([k, v]) => [k, REDACTED_HEADERS.has(k.toLowerCase()) ? "[REDACTED]" : v])
  );
}

app.use((req, res, next) => {
  logger.info({ method: req.method, path: req.path, headers: sanitizeHeaders(req.headers) });
  next();
});
```

**Why it is appropriate:** Fails fast on missing secrets, logs structured metadata without request bodies, and redacts credential-bearing headers.

**How to verify:** Confirm server refuses to start without `STRIPE_SECRET_KEY` and test an authenticated `POST /login` request to verify neither password nor `Authorization` token appears in log output.

---

## Common False Positives

- **Flagging public client keys (`pk_live_...`, public OAuth client IDs, public CAPTCHA site keys) as leaked secrets:** Verify whether the key is meant to be public or secret before flagging.
- **Flagging obvious synthetic test fixtures (`"test-secret-for-unit-tests-only"`) inside `tests/`:** Distinguish local test fixtures from production secrets or hardcoded production fallbacks.
- **Recommending HashiCorp Vault or AWS Secrets Manager to a tiny static/hobby project with zero persistent secrets:** Keep secrets tooling proportional to operational risk and deployment platform.

---

## Related References

- [secure-configuration.md](./secure-configuration.md) — Environment defaults, headers, and CORS hardening.
- [encryption-and-data-protection.md](./encryption-and-data-protection.md) — Cryptographic key lifecycle and rotation.
- [authentication.md](./authentication.md) — JWT signing keys and credential handling.
