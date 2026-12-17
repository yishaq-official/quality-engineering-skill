# Backend Quality

## Purpose and Scope

Backend services enforce **authoritative business invariants, trust boundaries, resource stability, and reliable persistence**. Because backend code runs in trusted infrastructure on behalf of many concurrent clients, local mistakes—like blocking an event loop, leaking connections, or trusting client-supplied fields—can impact availability and data integrity system-wide.

---

## Core Backend Engineering Pillars

### 1. Request Lifecycle and Boundary Validation
Every external input (HTTP body, query params, headers, uploaded files, queue messages, webhook payloads) crosses a trust boundary:

- Parse and validate **shape, types, lengths, ranges, and allowed values** at the boundary using explicit schemas before passing data into business logic.
- Reject unexpected/unknown fields or map strictly via allowlists so clients cannot overwrite internal attributes (e.g., `role`, `isAdmin`, `accountBalance`).
- Never trust client-supplied prices, ownership IDs, or workflow states—derive authoritative state from server-side records and authenticated identity.

### 2. Runtime Concurrency and Non-Blocking Execution
Understand the concurrency model of the backend runtime:

- **Single-threaded event loops (Node.js, Python `asyncio`):** CPU-heavy work (large crypto/compression loops, synchronous JSON/XML parsing of huge payloads, sync file I/O like `fs.readFileSync`) blocks *every* concurrent request. Offload CPU-heavy work or use async/streaming APIs.
- **Thread/worker-pool runtimes (Go, Java, standard WSGI Python):** Watch for unbounded goroutine/thread spawning, missing context cancellation/timeouts, and shared mutable state without synchronization.

### 3. Resource, Stream, and Connection Management
- **Connections & pools:** Reuse managed database and HTTP client pools rather than opening fresh TCP/TLS/DB connections per request; ensure timeouts are configured on both connection acquisition and request execution.
- **Streaming large payloads:** Avoid loading large uploads, exports, or file downloads wholly into memory (`Buffer.concat` / `read()`); stream with size limits enforced at the boundary.
- **Cleanup guarantees:** Always release file descriptors, locks, and DB transactions via `try/finally`, `using`, `with`, or `defer`.

### 4. Separation of Synchronous Requests vs. Background Work
Slow or failure-prone external side effects (sending emails, generating large PDFs, calling slow third-party webhooks) inside a synchronous HTTP handler tie up request workers and trigger client timeouts.

- **Proportional response:** For small single-instance apps, an in-process async task queue or lightweight database-backed job table may be entirely adequate—do not automatically prescribe Kafka, RabbitMQ, or Redis clusters unless throughput, durability, or multi-worker distribution requires them.

### 5. Operational vs. Programmer Error Handling
- **Operational errors** (invalid input, record not found, upstream timeout): Handle predictably, log with useful context, and return clean client responses.
- **Programmer bugs** (null dereference, invariant violation): Fail fast/loudly in diagnostics, avoid leaving partial corrupted state, and never leak internal stack traces or credentials in HTTP responses.

### 6. Configuration and Dependency Wiring
Validate required environment configuration at startup (fail fast with clear messages if a required secret or DSN is missing) and wire dependencies cleanly at the application composition root.

---

## How to Investigate Backend Implementations

1. **Trace a write endpoint end-to-end:** Follow input parsing -> validation -> authentication/authorization -> transaction/business logic -> persistence -> response serialization.
2. **Check outbound HTTP and DB calls:** Look for missing timeouts (`fetch`/`axios`/`requests` with no timeout), unbounded payload reads, or N+1 query loops inside request handlers.
3. **Inspect startup and shutdown:** Check whether config is validated at boot and whether graceful shutdown drains in-flight requests and closes DB pools.
4. **Check async/runtime hazards:** Look for unawaited promises (floating promises that silently drop errors), sync I/O inside async handlers, or `defer` inside loops (Go resource leaks).

---

## Practical Example: Unbounded Upload, Sync Blocking, and Missing Timeout

### Flawed Implementation (Node.js / Express)

```javascript
app.post("/api/reports/import", async (req, res) => {
  const raw = JSON.stringify(req.body); // assumes body-parser buffered arbitrary payload
  fs.writeFileSync(`/tmp/${req.body.filename}`, raw); // path traversal + sync I/O blocking loop!
  const enrichment = await fetch("https://partner.example.com/enrich", {
    method: "POST",
    body: raw,
  }); // no timeout, unvalidated upstream status
  res.json(await enrichment.json());
});
```

**Why it is flawed:**
1. Uses `req.body.filename` directly in a path (path traversal risk) and writes synchronously (`writeFileSync`), blocking the Node event loop.
2. No boundary validation on `req.body` or body-size checks.
3. Outbound `fetch` lacks an `AbortSignal.timeout(...)` and ignores non-2xx upstream status codes.
4. Temporary file is never cleaned up.

### Improved Implementation (Node.js / Express)

```javascript
import { randomUUID } from "node:crypto";
import fs from "node:fs/promises";
import path from "node:path";
import os from "node:os";

app.post("/api/reports/import", requireAuth, async (req, res, next) => {
  const parsed = ReportImportSchema.safeParse(req.body);
  if (!parsed.success) {
    return res.status(400).json({ code: "INVALID_INPUT", details: parsed.error.flatten() });
  }

  const tempPath = path.join(os.tmpdir(), `report-${randomUUID()}.json`);
  try {
    await fs.writeFile(tempPath, JSON.stringify(parsed.data), { mode: 0o600 });

    const upstream = await fetch("https://partner.example.com/enrich", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(parsed.data),
      signal: AbortSignal.timeout(5000),
    });

    if (!upstream.ok) {
      return res.status(502).json({ code: "UPSTREAM_UNAVAILABLE" });
    }
    const result = EnrichmentResponseSchema.parse(await upstream.json());
    return res.status(200).json(result);
  } catch (err) {
    return next(err);
  } finally {
    await fs.rm(tempPath, { force: true }).catch(() => {});
  }
});
```

**Why it is appropriate:** Validates inputs and upstream responses explicitly, enforces authentication, eliminates user-controlled file paths using `randomUUID()`, uses non-blocking async file I/O with restrictive permissions (`0o600`) and `finally` cleanup, and bounds outbound HTTP latency via `AbortSignal.timeout`.

**How to verify:** Test invalid payload rejection (`400`), upstream timeout handling, upstream `500` mapping (`502`), and confirm temp files are deleted on both success and failure paths.

---

## Common False Positives

- **Flagging `fs.readFileSync` during initial server startup:** Synchronous reads at process boot (loading config or TLS certs once before listening) are harmless and often simpler; only flag sync I/O on request/hot paths.
- **Demanding message queues (Kafka/RabbitMQ/SQS) for lightweight async tasks:** Sending an occasional welcome email via a non-blocking background promise or simple DB-backed job runner may be completely adequate for low-volume apps.
- **Assuming every global/module-level variable is unsafe:** Read-only config constants or managed thread-safe/async-safe connection pools at module scope are standard practice.

---

## Related References

- [application-architecture.md](./application-architecture.md) — Layering, trust boundaries, and composition roots.
- [api-design.md](./api-design.md) — Contract design, pagination, and error semantics.
- [distributed-systems.md](./distributed-systems.md) — Assessing when cross-service distribution is warranted.
