# Scalability and Concurrency

## Purpose and Scope

Scalability and concurrency determine whether an application **remains correct and responsive as user traffic, data volume, or concurrent requests grow**.

**Proportionality rule:** Evaluate scalability against the application's actual architecture and expected workload. A small internal tool or early-stage monolith does **not** automatically need horizontal auto-scaling, distributed caches, load balancers, or message queues.

---

## Scaling Principles and Architectural Fit

### 1. Vertical vs. Horizontal Scaling
- **Vertical scaling** (bigger CPU/RAM/DB instance + clean queries/indexes) handles substantial load with zero distributed complexity.
- **Horizontal scaling** (running multiple stateless app instances behind a load balancer) requires **stateless application design**—any instance must be able to serve any request.

### 2. Stateless Design Hazards (When Running >1 Instance)
If an application is deployed (or planned to deploy) across multiple workers/replicas or behind a load balancer, inspect for **process-local state**:
- **In-memory sessions** (`express-session` default `MemoryStore` logs users out randomly across replicas and leaks memory in production!).
- **Local filesystem uploads** saved to `./uploads/` on instance A cannot be read when a request hits instance B (requires shared object storage or mounted shared volume).
- **In-memory rate limiters / schedulers:** In-memory rate limits split capacity across `N` instances; uncoordinated cron tasks inside web processes run `N` times concurrently across `N` replicas!

### 3. Application-Level Concurrency and Bounded Fan-Out
Even on a single server, unconstrained concurrency causes resource exhaustion:
- **Bound outbound concurrency:** Firing unbounded `Promise.all(10000Items.map(fetch))` or spawning 10,000 goroutines exhausts file descriptors, DB connection pools, and memory. Use bounded semaphores / worker pools.
- **Shared mutable state:** In multi-threaded or shared-memory async environments, protect shared counters, caches, or lazy-init singletons against race conditions and interleaved `await` mutations (check-await-mutate bugs).
- **Resource limits:** Enforce max request sizes, max upload sizes, max concurrent jobs, and DB pool caps (`maxConnections`) matching database server capacity.

### 4. Asynchronous Offloading vs. Overengineering
When slow or bursty work (bulk imports, heavy reports, third-party webhooks) blocks web workers, move it to background execution (see [background-processing.md](./background-processing.md)). Use the simplest mechanism that satisfies durability and throughput requirements.

---

## How to Investigate Scalability and Concurrency

1. **Check deployment model assumptions:** Inspect `Dockerfile`, `docker-compose.yml`, Procfiles, or serverless/K8s configs if present. Is the app single-process, multi-worker (`gunicorn -w 4` / Node cluster), or multi-replica?
2. **Audit shared state in memory or local disk:** Look for global `Map`/`dict` stores used for sessions, rate limits, locks, or `uploads/` writes to local disk.
3. **Inspect unbounded fan-out and pool limits:** Look for `Promise.all` over dynamic user/DB arrays, unbounded `go func()` in loops, or DB pools without connection limits/timeouts.
4. **Trace concurrent read-modify-write paths:** Cross-check persistence concurrency rules in [transactions-and-concurrency.md](../database/transactions-and-concurrency.md).

---

## Practical Example: Unbounded Fan-Out & Process-Local Cron Hazard

### Flawed Implementation (Node.js)

```javascript
// 1. Spawns potentially thousands of simultaneous HTTP calls + exhausts sockets
async function notifySubscribers(subscriberIds) {
  await Promise.all(subscriberIds.map((id) => sendWebhook(id)));
}

// 2. Embedded cron inside web server runs N duplicate copies if scaled to N instances
setInterval(() => {
  generateDailyInvoices();
}, 86_400_000);
```

**Why it is flawed:**
1. With 5,000 subscribers, `Promise.all` opens 5,000 concurrent connections simultaneously, exhausting sockets/memory and causing cascading timeouts.
2. Embedding `setInterval` directly inside horizontally scaled web processes causes duplicate invoice generation across every worker/replica (and loses schedule state on restart).

### Improved Implementation (Bounded Concurrency + Safe Scheduling)

- For fan-out, process in bounded batches/concurrency pool (e.g., concurrency limit `10`) or enqueue individual jobs for durable retryable delivery.
- For scheduled billing jobs, run a dedicated single-runner scheduler/cron entrypoint paired with database-level idempotency / advisory lock (`UNIQUE (invoice_period, account_id)`) so duplicate triggers remain harmless.

**How to verify:** Test fan-out with a large synthetic list confirming active concurrent calls never exceed the configured cap, and verify concurrent `generateDailyInvoices()` invocations cannot double-create invoices.

---

## Common False Positives

- **Demanding Redis session stores and S3 object storage for a single-instance internal tool:** If the app runs as one instance by design and documents that constraint, local/SQLite/DB-backed storage is often completely fine.
- **Flagging multi-process Gunicorn/Uvicorn workers as broken when they already store sessions in signed cookies or the shared database:** Inspect where state actually lives before claiming multi-worker incompatibility.
- **Recommending Kubernetes HPA/auto-scaling during code review:** Infrastructure scaling topology belongs to deployment requirements unless the code actively blocks stateless execution where multi-instance deployment is intended.

---

## Related References

- [background-processing.md](./background-processing.md) — Safely offloading slow or bursty workloads.
- [performance-engineering.md](./performance-engineering.md) — Algorithmic complexity, memory bounds, and caching trade-offs.
- [transactions-and-concurrency.md](../database/transactions-and-concurrency.md) — Persistence-level race conditions and locking.
- [distributed-systems.md](../architecture/distributed-systems.md) — Evaluating when multi-service scaling is justified.
