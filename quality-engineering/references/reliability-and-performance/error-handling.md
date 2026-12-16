# Error Handling

## Purpose and Scope

Error handling determines **how software behaves when assumptions break**—invalid inputs, failed network calls, exhausted resources, or unexpected exceptions. Poor error handling silently corrupts data, leaks sensitive internals to users, leaves locks/files dangling, or fails open on security boundaries (OWASP `A10:2025 – Mishandling of Exceptional Conditions`).

For API error envelope contracts, see [api-design.md](../architecture/api-design.md). For structured telemetry and alerting, see [observability.md](./observability.md).

---

## Core Error Handling Principles

### 1. Distinguish Operational Errors from Programmer Bugs
- **Operational errors** are expected runtime conditions: malformed user input, missing records, upstream HTTP timeouts, uniqueness conflicts. Handle them explicitly, map them to clean domain/HTTP responses, and preserve system stability.
- **Programmer bugs** are invariant violations (`TypeError`, nil pointer dereference, unhandled enum variant). Catch them at the boundary (`500` handler / top-level worker trap), log full diagnostic context internally, and never pretend the operation succeeded.

### 2. Never Swallow Failures Silently
Empty `catch {}` or `except Exception: pass` blocks erase the signal that something broke, causing downstream code to proceed with `null`, partial state, or stale data. Only ignore an error deliberately when its failure is genuinely harmless (e.g., best-effort `rm` of an already-deleted temp file in `finally`)—and document *why*.

### 3. Fail Closed on Security and State Invariants
When an authentication, authorization, signature-check, or validation step throws unexpectedly, the fallback must **always deny access or abort the mutation**—never allow access or proceed by default.

### 4. Preserve Diagnostic Context Without Exposing Internals
- Wrap/chain lower-level errors with contextual metadata internally so operators can trace *which* operation failed, while returning **generic, safe messages** to external callers (never raw SQL errors, file paths, stack traces, or secret-bearing connection strings).
- Release locks, file descriptors, and transactions deterministically (`try/finally`, `with`, `using`, `defer`) on every error path.

---

## How to Investigate Error Handling

1. **Search for broad catches and silent fallbacks:** Inspect `catch (err)`, `except Exception`, `.catch(() => ...)`, and ignored error return values (`_ = ...` in Go).
2. **Trace error middleware / global handlers:** Check what an unhandled exception produces in HTTP responses (stack trace vs. safe structured JSON) and whether expected domain errors (`NotFoundError`, `ValidationError`) map to `4xx` rather than noisy `500`s.
3. **Inspect partial-write cleanup:** When a multi-step operation fails halfway (after uploading a file or charging a card, before committing DB state), trace whether cleanup, rollback, or compensation runs.

---

## Practical Example: Swallowed Exception & Leaked Stack vs. Safe Explicit Handling

### Flawed Implementation (Python)

```python
def export_user_report(user_id: int):
    try:
        data = fetch_billing_summary(user_id)
        write_audit_log(user_id, "EXPORT")
        return {"ok": True, "data": data}
    except Exception as exc:
        # Leaks internal exception / DB details to caller AND returns HTTP 200-style payload!
        return {"ok": False, "error": str(exc)}
```

### Improved Implementation (Python)

```python
@app.get("/api/reports/billing")
def export_user_report(current_user: User = Depends(get_current_user)):
    try:
        data = fetch_billing_summary(current_user.id)
    except BillingUpstreamTimeout as exc:
        logger.warning("Billing summary timeout", extra={"user_id": current_user.id}, exc_info=exc)
        raise HTTPException(status_code=504, detail="Billing service temporarily unavailable")

    write_audit_log(current_user.id, "EXPORT")
    return {"data": data}
```

*(Unexpected programmer/DB exceptions propagate to the global exception handler, which logs full context with a correlation ID and returns a generic `500` Problem Details payload.)*

**Why it is appropriate:** Catches only the specific recoverable operational failure (`BillingUpstreamTimeout`), maps it to an accurate `504` without raw internals, avoids logging a false `"EXPORT"` audit event on failure, and relies on centralized handling for unexpected faults.

**How to verify:** Unit/integration-test upstream timeout (`504` with safe message, no audit log written) and simulate an unexpected DB exception (`500` with no stack trace or SQL text in response body).

---

## Common False Positives

- **Flagging `catch` blocks that rethrow or return typed `Result` errors:** Explicit catch-log-rethrow or error mapping is healthy, not error swallowing.
- **Flagging best-effort cleanup catches in `finally` (`await fs.rm(...).catch(() => {})`):** Suppressing cleanup-only errors after the main error is already handled prevents masking the primary exception.

---

## Related References

- [observability.md](./observability.md) — Structured error logging, correlation IDs, and operational alerting.
- [api-design.md](../architecture/api-design.md) — Consistent HTTP status codes and RFC 9457 error shapes.
- [security-foundations.md](../security/security-foundations.md) — Fail-closed design principles.
