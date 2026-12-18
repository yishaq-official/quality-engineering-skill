# Application Security

## Purpose and Scope

Application security addresses vulnerabilities arising from **how untrusted input, state transitions, external requests, files, and browser responses are processed**. Guided by OWASP Top 10:2025, OWASP ASVS v5.0.0, and CWE, the quality engineer's job is not to drop vulnerability names—it is to trace *how* an implementation allows an attacker to cross a trust boundary and verify whether existing defenses actually hold.

---

## Core Vulnerability Classes and Mechanistic Reasoning

### 1. Injection (SQL, Command, LDAP, Template) — `A05:2025`
**Mechanism:** Untrusted data is concatenated into an interpreter command (SQL query, OS shell, template engine, regex/eval) where syntax characters alter execution structure.

- **SQL Injection (CWE-89):** Use parameterized queries / prepared statements for all values. Note: table/column identifiers and `ORDER BY` directions cannot be SQL-parameterized—validate them against strict static allowlists (`{"created_at", "name"}`).
- **Command Injection (CWE-78):** Avoid spawning shells (`shell=True`, `exec()`, `sh -c`) with dynamic input. Pass argument arrays directly (`execFile`, `subprocess.run([...], shell=False)`) and validate arguments against strict allowlists.
- **Important distinction:** Input validation rejects obviously malformed data, but **structural separation (parameterization / argument arrays) is the primary defense**.

### 2. Cross-Site Scripting (XSS — CWE-79)
**Mechanism:** Untrusted data enters a browser DOM, HTML, attribute, URL, or script context without context-appropriate encoding or sanitization, executing attacker script in the victim's origin.

- **Output encoding vs. input validation:** Input validation does *not* replace output encoding (characters like `<`, `"`, `'` may be legitimate in names or comments). Encode on output according to context (HTML body, attribute, URL, JS).
- **Framework awareness:** React JSX, Vue templates, Angular templates, and auto-escaping server templates (Jinja2 autoescape, Go `html/template`) escape HTML body/attribute text automatically. Focus investigation on **escape hatches** (`dangerouslySetInnerHTML`, `v-html`, `|safe`, `innerHTML`, unvalidated `href`/`src` allowing `javascript:`).

### 3. Cross-Site Request Forgery (CSRF — CWE-352)
**Mechanism:** A third-party site tricks a victim's browser into sending an authenticated state-changing request because browsers attach ambient credentials (cookies, HTTP Basic auth) automatically.

- **Architecture dependency:**
  - Applications authenticating via **cookies** on state-changing requests (`POST`, `PUT`, `PATCH`, `DELETE`) require explicit server-side CSRF verification—such as synchronizer/double-submit CSRF tokens or `Sec-Fetch-Site` (Fetch Metadata) validation—with `SameSite=Lax`/`Strict` as defense-in-depth (not as the sole protection, since `SameSite` shares trust across sibling subdomains and requires `GET` routes to remain strictly side-effect-free).
  - Stateless APIs authenticating strictly via explicit `Authorization: Bearer ...` headers are generally **not** vulnerable to classic CSRF because cross-origin pages cannot attach custom `Authorization` headers without CORS preflight approval—**provided** the server does not also accept cookie fallback auth. Always separately check where the client stores those bearer tokens (e.g., XSS risk in `localStorage` vs. `HttpOnly` cookie trade-offs).

### 4. Server-Side Request Forgery (SSRF — CWE-918, `A01:2025`)
**Mechanism:** Server code fetches a URL supplied or influenced by a user (webhooks, URL previews, PDF generators, import-by-URL), enabling access to cloud metadata (`169.254.169.254`), localhost admin ports, or internal services.

- **Defense:** Prefer strict domain/IP allowlists; if arbitrary public URLs must be fetched, resolve DNS carefully, block loopback/private/link-local/reserved IP ranges *after* resolution (protecting against DNS rebinding and HTTP redirects), and disable unnecessary URL schemes (`file://`, `gopher://`).

### 5. Path Traversal and File Uploads (CWE-22, CWE-434)
- **Path traversal:** Joining user filenames (`path.join(base, userFile)`) allows `../../etc/passwd`. **Prefer mapping opaque server-generated IDs** to stored objects/keys so user input never reaches filesystem path APIs. If local path lookup is unavoidable, canonicalize paths and use structured path-containment APIs (`Path.is_relative_to(base)` in Python 3.9+, `os.path.commonpath`, or `path.relative(base, target)` verifying no `..` or root escape)—never raw string-prefix checks (`startsWith(base)` can accept sibling paths like `/uploads-evil`). Also account for symlinks and check-then-open TOCTOU races where local untrusted writers exist.
- **File uploads:** Never trust `Content-Type` or original filename alone. Enforce size limits, verify file magic bytes/structure if needed, generate random server filenames, store outside web-executable roots (or on object storage served with safe `Content-Disposition` / isolated domain).

### 6. Insecure Deserialization, Open Redirects, and Clickjacking
- **Insecure deserialization (CWE-502):** Never pass untrusted bytes to native object deserializers capable of gadget execution (`pickle`, `yaml.load` without `SafeLoader`, PHP `unserialize`, Java `ObjectInputStream`). Use data-only formats like JSON with schema validation.
- **Open redirects (CWE-601):** Validate `next`/`redirect_to` targets to permit only relative paths (checking against protocol-relative `//evil.com`) or explicit allowlisted origins.
- **Clickjacking:** Protect sensitive UI views with `Content-Security-Policy: frame-ancestors 'none'` (or `'self'`) and `X-Frame-Options`.

### 7. HTTP Request Smuggling Awareness
Aware at reverse-proxy / load-balancer boundaries when front-end proxies and back-end servers parse `Content-Length` / `Transfer-Encoding` differently; ensure modern, aligned HTTP/1.1 or HTTP/2 termination in deployment architecture.

---

## How to Investigate Application Security

1. **Trace inputs through actual handlers and templates:** Check whether framework auto-escaping, ORM parameterization, or CSRF middleware is globally enabled and whether any route disables or bypasses it.
2. **Inspect custom raw queries, shell calls, file paths, and outbound `fetch`/`requests`:** These are where frameworks drop out of safe defaults.
3. **Verify mitigation completeness:** E.g., checking only `url.startsWith("https://")` does not block SSRF to internal `https://` hosts; checking `filename.replace("../", "")` is bypassed by `....//`.

---

## Practical Example: Path Traversal & Naive Sanitization vs. Canonical Containment

### Flawed Implementation (Python / Flask)

```python
@app.get("/download")
def download_file():
    name = request.args.get("file", "")
    # Naive strip is trivially bypassed by "....//....//etc/passwd"
    safe_name = name.replace("../", "")
    return send_file(os.path.join("/var/app/uploads", safe_name))
```

**Why it is flawed:** Single-pass string replacement (`replace("../", "")`) does not normalize paths or prevent `....//`, backslash variants, or absolute paths (`os.path.join("/var/app/uploads", "/etc/passwd")` discards the base directory in Python!).

### Improved Implementation (Python / Flask)

```python
from pathlib import Path
from werkzeug.utils import secure_filename

UPLOAD_ROOT = Path("/var/app/uploads").resolve()

@app.get("/download")
@require_auth
def download_file():
    raw_name = request.args.get("file", "")
    filename = secure_filename(raw_name)
    if not filename:
        abort(400)

    candidate = UPLOAD_ROOT / filename
    if candidate.is_symlink():
        abort(404)

    target = candidate.resolve()
    if not target.is_relative_to(UPLOAD_ROOT) or not target.is_file():
        abort(404)

    return send_file(target, as_attachment=True)
```

*(Preferred design: map an opaque database/UUID `file_id` to a server-generated object key or path rather than accepting user-supplied filenames—eliminating traversal and local symlink TOCTOU races entirely.)*

**Why it is appropriate:** Strips path separators via `secure_filename`, rejects symlinks before resolution, checks structured containment via `Path.is_relative_to(UPLOAD_ROOT)` (Python 3.9+; avoids brittle string-prefix bugs and scales to subdirectories), enforces auth, and serves as an attachment. *(Where untrusted local processes can modify `UPLOAD_ROOT` concurrently, open with `O_NOFOLLOW`/directory file descriptors or use object storage to prevent TOCTOU races.)*

**How to verify:** Test `../etc/passwd`, `....//etc/passwd`, `/etc/passwd`, sibling path names (e.g., `/var/app/uploads-evil`), symlinks pointing outside `UPLOAD_ROOT`, missing file (`404`), and valid file download (`200`).

---

## Common False Positives

- **Flagging `SELECT * FROM users WHERE id = $1` or ORM `.filter(id=user_id)` as SQL injection:** Parameterized queries safely separate SQL code from data.
- **Flagging missing anti-CSRF tokens on pure `Authorization: Bearer` REST APIs with no cookie auth:** Check the actual authentication transport before recommending CSRF middleware.
- **Flagging `innerHTML` or `dangerouslySetInnerHTML` without checking whether the value is sanitized or purely static:** Trace the origin of the string first.

---

## Related References

- [security-foundations.md](./security-foundations.md) — Trust boundaries and defense in depth.
- [api-security.md](./api-security.md) — API-specific threat surface, webhooks, and resource consumption.
- [secure-configuration.md](./secure-configuration.md) — CSP, CORS, security headers, and safe defaults.
- [owasp-resources.md](../standards/owasp-resources.md) — OWASP Top 10:2025, ASVS v5.0.0, and CWE mappings.
