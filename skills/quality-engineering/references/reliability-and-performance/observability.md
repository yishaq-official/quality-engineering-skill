# Error Observability, Logging, and Monitoring

## Purpose and Scope

Observability makes system behavior **diagnosable in production** without guessing or attaching interactive debuggers. Always distinguish **application-level logging** (structured events emitted by code) from **operational monitoring and alerting** (metrics, health probes, uptime checks, and alert routing—mostly deployment-dependent).

---

## Core Observability Pillars

### 1. Structured Logging and Appropriate Levels
Prefer structured logs (JSON or consistent key=value pairs) over free-form concatenated strings so logs are searchable and parseable:
- **`ERROR`:** Unexpected failures, unhandled exceptions, broken invariants, exhausted job retries requiring operator attention.
- **`WARN`:** Recoverable anomalies (upstream retry succeeded, degraded fallback used, approaching threshold).
- **`INFO`:** Key lifecycle milestones (server started, migration applied, job completed, auth/audit events).
- **`DEBUG`:** Verbose diagnostic trace disabled by default in production.

**Signal-to-noise warning:** Logging expected `404` or `400` validation rejections as `ERROR` triggers alert fatigue and hides real outages.

### 2. Correlation IDs and Distributed Context
Generate or propagate a request/correlation ID (`X-Request-ID` / trace ID) at the ingress boundary, include it in every log line emitted during that request, pass it into downstream HTTP calls and background jobs, and return it in safe `500` error responses so user bug reports map directly to server logs.

### 3. Security Audit Logging (`A09:2025`)
Record high-risk security events with actor ID, timestamp, outcome, target resource, and source IP (when trusted):
- Login successes/failures and MFA challenges.
- Password resets, email changes, and API key/token creation or revocation.
- Role/permission changes, tenant membership updates, and privileged admin actions.

### 4. Protecting Sensitive Data in Logs
**Never log secrets, tokens, session cookies, passwords, or unnecessary raw PII** (see [secrets-management.md](../security/secrets-management.md)). Redact sensitive fields centrally in logger serializers—and guard against log injection (newlines/control chars in unescaped user strings forging log entries in plain-text logs).

### 5. Health Checks and Operational Monitoring
- **Liveness probe (`/healthz`):** Fast, zero-dependency check confirming the process event loop/runtime is responsive.
- **Readiness probe (`/readyz`):** Verifies critical owned dependencies (e.g., lightweight `SELECT 1` with short timeout) before accepting load-balancer traffic. **Avoid** having `/readyz` call external third-party APIs—otherwise a partner outage makes your orchestrator kill all your healthy app pods!
- **Deployment honesty:** Metrics dashboards, APM, uptime monitors, WAF/edge security alerting, and PagerDuty/Slack alert rules generally live outside application code; state clearly what cannot be verified from source code alone.

---

## How to Investigate Observability

1. **Inspect logger configuration:** Check whether structured logging, log levels, and header/field redaction exist centrally.
2. **Trace request/error paths:** When an error occurs in an API handler or background worker, are request IDs, user/tenant context (non-sensitive IDs), and root cause errors logged cleanly?
3. **Inspect health endpoints:** Check whether `/health` or `/ready` runs expensive queries or external calls, and whether auth/monitoring endpoints accidentally expose sensitive `env`/config/metrics publicly.

---

## Practical Example: Unstructured Secret-Leaking Logs vs. Safe Structured Telemetry

### Flawed Implementation (Python / FastAPI)

```python
@app.post("/login")
def login(payload: LoginRequest):
    print(f"Login attempt: {payload.dict()}")  # Logs plaintext password!
    ...

@app.get("/health")
def health(db: Session = Depends(get_db)):
    requests.get("https://partner-api.example.com/ping")  # Third-party outage marks app unhealthy!
    return {"status": "ok", "env": dict(os.environ)}      # Leaks all env secrets publicly!
```

### Improved Implementation (Python / FastAPI)

```python
@app.post("/login")
def login(request: Request, payload: LoginRequest):
    request_id = getattr(request.state, "request_id", None)
    user = authenticate(payload.email, payload.password)
    if not user:
        logger.info("auth.login_failed", extra={"request_id": request_id, "email_domain": payload.email.split("@")[-1]})
        raise HTTPException(status_code=401, detail="Invalid credentials")

    logger.info("auth.login_succeeded", extra={"request_id": request_id, "user_id": user.id})
    return issue_session(user)

@app.get("/healthz")
def liveness():
    return {"status": "ok"}

@app.get("/readyz")
def readiness(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ready"}
```

**Why it is appropriate:** Uses structured audit logging with correlation IDs, never logs passwords or raw environment secrets, and cleanly separates zero-dependency liveness (`/healthz`) from owned-DB readiness (`/readyz`).

---

## Common False Positives

- **Demanding OpenTelemetry distributed tracing collectors for a single-process monolith:** Structured JSON logs with a `requestId` and basic error tracking often provide full observability without distributed tracing infrastructure.
- **Flagging `console.log` in CLI tools meant to print user output to stdout:** Distinguish CLI user output from server diagnostic logging.

---

## Related References

- [error-handling.md](./error-handling.md) — Catching, classifying, and propagating failures safely.
- [secrets-management.md](../security/secrets-management.md) — Preventing credential exposure in logs.
- [owasp-resources.md](../standards/owasp-resources.md) — `A09:2025 – Security Logging and Alerting Failures`.
