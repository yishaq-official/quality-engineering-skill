# Resilience and Fault Tolerance

## Purpose and Scope

Resilience ensures an application **contains failures, recovers gracefully from transient external faults, and avoids cascading outages** when dependencies slow down or fail.

Evaluate resilience mechanisms against actual dependency criticality: internal monolithic modules do not need circuit breakers, whereas external payment, identity, or partner APIs on live request paths do need bounded failure behavior.

---

## Core Resilience Patterns

### 1. Bounded Timeouts Everywhere
The most common production outage trigger is an **unbounded network or lock wait**. Every outbound HTTP request, database query, cache call, and queue operation must define explicit timeouts (connection timeout + total request deadline). Without timeouts, one hung partner API holds request workers open until your entire server stops responding.

### 2. Retries with Exponential Backoff, Jitter, and Idempotency
Retries turn brief network blips into invisible recoveries—or turn minor slowdowns into total outages ("retry storms") if misconfigured:
- **Retry only transient errors:** Timeouts, connection resets, `429 Too Many Requests` (respecting `Retry-After`), `502`, `503`, `504`. Never retry deterministic client errors (`400`, `401`, `403`, `404`, `422`).
- **Require idempotency:** Only retry `GET`/safe reads or mutations backed by explicit idempotency keys (`POST /charges` with `Idempotency-Key`).
- **Use capped exponential backoff + jitter:** Random jitter spreads retry bursts so thousands of clients don't hit a recovering upstream in lockstep.
- **Limit total retry budget:** Cap both attempt count (e.g., 2–3 attempts on synchronous paths) and total elapsed deadline.

### 3. Fault Isolation (Bulkheads) and Graceful Degradation
- **Isolate non-critical failures:** If an optional analytics tracker, avatar service, or product-recommendations widget fails, degrade gracefully (skip widget / return cached fallback) instead of failing the entire checkout or page load with `500`.
- **Separate pools/limits (bulkheads):** Keep slow third-party integrations on bounded connection/worker pools so they cannot starve critical health checks or core DB queries.

### 4. Circuit Breakers (Use Only When Justified)
A circuit breaker temporarily fast-fails calls to a dependency experiencing sustained failures so workers don't waste full timeout budgets on every request while giving the dependency room to recover.
- **Proportionality:** Useful on high-throughput services calling flaky external APIs; unnecessary overhead for low-traffic apps or single-DB monoliths where bounded timeouts and retries suffice.

---

## How to Investigate Resilience in Existing Code

1. **Audit all outbound HTTP/SDK clients:** Check `fetch`, `axios`, `requests`, `httpx`, `http.Client` (note: Go's default `http.DefaultClient` has **no timeout**!).
2. **Inspect retry loops:** Check what errors trigger retries, whether a max retry count exists, whether backoff+jitter is used, and whether retried `POST` requests send idempotency keys.
3. **Trace optional dependency failures:** Does an exception from email/analytics/notification helpers abort the main API response unnecessarily, or degrade gracefully?

---

## Practical Example: Unbounded Go Client & Unsafe Retry vs. Bounded Resilient Call

### Flawed Implementation (Go)

```go
func chargeCustomer(payload []byte) error {
    // Bug 1: http.DefaultClient has zero timeout!
    // Bug 2: Tight loop retries POST without idempotency key or backoff, even on 400 Bad Request!
    for i := 0; i < 5; i++ {
        resp, err := http.Post("https://billing.example.com/charge", "application/json", bytes.NewReader(payload))
        if err == nil && resp.StatusCode == 200 {
            resp.Body.Close()
            return nil
        }
        if resp != nil {
            resp.Body.Close()
        }
    }
    return errors.New("charge failed")
}
```

### Improved Implementation (Go)

```go
var billingClient = &http.Client{Timeout: 5 * time.Second}

func chargeCustomer(ctx context.Context, payload []byte, idempotencyKey string) error {
    req, err := http.NewRequestWithContext(ctx, http.MethodPost, "https://billing.example.com/charge", bytes.NewReader(payload))
    if err != nil {
        return err
    }
    req.Header.Set("Content-Type", "application/json")
    req.Header.Set("Idempotency-Key", idempotencyKey)

    resp, err := billingClient.Do(req)
    if err != nil {
        return fmt.Errorf("billing request failed: %w", err)
    }
    defer resp.Body.Close()

    if resp.StatusCode >= 200 && resp.StatusCode < 300 {
        return nil
    }
    return &UpstreamError{Status: resp.StatusCode, Retryable: resp.StatusCode == 429 || resp.StatusCode >= 500}
}
```

*(Caller applies bounded exponential backoff + jitter only when `Retryable == true` or transient network errors occur, respecting `ctx.Done()`.)*

**Why it is appropriate:** Bounds per-request latency (`Timeout: 5s` + `ctx`), attaches `Idempotency-Key` so retries cannot double-charge, distinguishes permanent `4xx` rejections from transient `429`/`5xx`, and closes response bodies reliably.

**How to verify:** Test with an `httptest.Server` simulating `400` (fails immediately without retry), `503` (marked retryable), and slow/hung response exceeding timeout (aborts within deadline).

---

## Common False Positives

- **Demanding circuit breakers (e.g., Resilience4j/Opossum) on every database query or internal module:** Databases are core dependencies—you cannot "degrade" around missing primary user data; use timeouts and pool bounds instead.
- **Flagging missing retries on synchronous user-facing `POST` mutations:** Often returning `503` promptly and letting the client or background queue retry with an idempotency key is safer than blocking a browser request for 30 seconds of server-side retries.

---

## Related References

- [background-processing.md](./background-processing.md) — Offloading retryable work out of synchronous paths.
- [error-handling.md](./error-handling.md) — Distinguishing recoverable transient faults from permanent errors.
- [distributed-systems.md](../architecture/distributed-systems.md) — Timeout budgets across multi-hop calls.
