# Secure Configuration

## Purpose and Scope

**Security Misconfiguration (`A02:2025`)** ranks #2 in OWASP Top 10:2025 because defaults meant for local developer convenience—verbose debug pages, permissive CORS, missing security headers, default admin accounts, or open proxy trust—frequently survive into production.

A quality engineer evaluates configuration relative to the **actual deployment architecture** (browser UI vs. public REST API vs. internal service) and separates source-configured settings from external proxy/CDN settings.

---

## Key Configuration Areas

### 1. Development vs. Production Defaults
- Ensure debug modes (`DEBUG=True` in Django/Flask, verbose error stack traces, GraphQL introspection/playground in sensitive APIs, Swagger/admin consoles if unintended) are disabled in production.
- Never allow missing production config to silently fall back to insecure defaults (e.g., defaulting `CORS_ORIGIN` to `*`, `COOKIE_SECURE` to `false`, or `TRUST_PROXY` to `true` unconditionally).

### 2. CORS (Cross-Origin Resource Sharing)
Remember: **CORS is a browser relaxation mechanism, not an authentication or authorization control.** Non-browser clients (`curl`, scripts) ignore CORS completely.

Common misconfigurations:
- Reflecting an arbitrary incoming `Origin` header verbatim (`Access-Control-Allow-Origin: <req.headers.origin>`) combined with `Access-Control-Allow-Credentials: true`—this allows *any* malicious website to make credentialed cross-origin requests and read responses!
- Naive suffix/substring origin matching (`origin.endsWith("example.com")` matches `evil-example.com`).
- Returning `Access-Control-Allow-Origin: *` alongside `Allow-Credentials: true` (invalid per spec, often indicative of confused config).

Use an explicit allowlist of exact trusted origins (`https://app.example.com`).

### 3. Security Headers (Context-Dependent)
Select headers appropriate to what the service serves:

- **HTML/Browser Applications:**
  - `Content-Security-Policy` (CSP): Restricts script, style, frame, and connect sources; `frame-ancestors 'none'` (or `'self'`) defends against clickjacking. Avoid `unsafe-inline` / `unsafe-eval` for scripts unless unavoidable and documented.
  - `X-Content-Type-Options: nosniff`: Prevents MIME-type sniffing.
  - `Referrer-Policy`: e.g., `strict-origin-when-cross-origin` to avoid leaking URL tokens/paths cross-origin.
  - `Strict-Transport-Security` (HSTS): Enforces HTTPS in browsers (configure at TLS edge/proxy once HTTPS is verified).
- **Pure JSON APIs:** `X-Content-Type-Options: nosniff`, `Cache-Control: no-store` for sensitive/authenticated data, and `frame-ancestors 'none'` are appropriate; complex script CSP directives are unnecessary if the API never serves HTML.

### 4. Reverse Proxy and Trusted IP Headers
Headers like `X-Forwarded-For`, `X-Forwarded-Proto`, and `Host` can be **spoofed by clients** unless stripped/overwritten by a trusted reverse proxy.
- Configure framework proxy trust (`app.set("trust proxy", 1)` in Express, `ProxyFix` hop count in Werkzeug) strictly to match the actual proxy hop count—blindly trusting `X-Forwarded-For` lets attackers bypass IP rate limits or spoof `https` detection.

### 5. Framework Security Middleware
Frameworks often include solid defaults (`helmet` in Express, Django `SecurityMiddleware` + `CSRFViewMiddleware`, Rails default headers). Verify they are enabled and not globally disabled for convenience.

---

## How to Investigate Configuration Security

1. **Inspect environment config loaders, CORS setup, and middleware registration order:** Check what runs globally on startup.
2. **Check whether headers/CORS are handled in app code or an external gateway/CDN:** If absent in app code, note whether Nginx/Cloudflare/API Gateway config—or direct app-binary TLS configuration (such as Go `http.Server.TLSConfig` / `ListenAndServeTLS`)—exists in the repo; if not, report honestly as deployment-dependent.
3. **Inspect error handlers and framework settings files** (`settings.py`, `next.config.*`, `server.ts`, `nginx.conf`).

---

## Practical Example: Dynamic Origin Reflection vs. Exact Origin Allowlist

### Flawed Implementation (Express)

```javascript
app.use((req, res, next) => {
  const origin = req.headers.origin;
  if (origin && origin.includes("example.com")) {
    res.setHeader("Access-Control-Allow-Origin", origin);
    res.setHeader("Access-Control-Allow-Credentials", "true");
  }
  next();
});
```

**Why it is flawed:** `origin.includes("example.com")` matches `https://example.com.attacker.test` or `https://attacker.test/?example.com`, allowing cross-origin credentialed requests from attacker domains.

### Improved Implementation (Express with `cors`)

```javascript
import cors from "cors";

const ALLOWED_ORIGINS = new Set(
  (process.env.ALLOWED_ORIGINS ?? "")
    .split(",")
    .map((o) => o.trim())
    .filter(Boolean)
);

app.use(
  cors({
    origin(origin, callback) {
      // Allow non-browser / same-origin requests without Origin header; reject unknown browser origins
      if (!origin || ALLOWED_ORIGINS.has(origin)) {
        return callback(null, true);
      }
      return callback(null, false);
    },
    credentials: true,
    methods: ["GET", "POST", "PUT", "PATCH", "DELETE"],
  })
);
```

**Why it is appropriate:** Matches exact configured origins (`https://app.example.com`) via set lookup, avoids substring/regex bypasses, and rejects untrusted browser origins cleanly without throwing unhandled 500s.

**How to verify:** Test requests with `Origin: https://app.example.com` (returns `Access-Control-Allow-Origin`), `Origin: https://app.example.com.evil.com` (no `ACAO` header), and no `Origin` header (allowed for server-to-server/same-origin).

---

## Common False Positives

- **Demanding CORS headers on a same-origin full-stack app:** If frontend and API share the exact same scheme, host, and port, CORS is unnecessary and leaving cross-origin access disabled is safer.
- **Demanding browser CSP script policies on a pure backend JSON API:** Only apply HTML/script CSP rules where HTML/active content is served.
- **Flagging `CORS: *` on a genuinely public, unauthenticated read-only data API (without `Allow-Credentials: true`):** Public open APIs intentionally permit cross-origin reads when no user credentials or private data are involved.

---

## Related References

- [application-security.md](./application-security.md) — XSS, clickjacking, and CSRF interactions with headers/CORS.
- [secrets-management.md](./secrets-management.md) — Separating environment secrets from public config.
- [security-foundations.md](./security-foundations.md) — Source-verifiable vs. deployment-dependent distinctions.
