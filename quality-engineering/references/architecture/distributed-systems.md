# Distributed Systems

## Purpose and Scope

Distributed architectures split computation and state across network boundaries. While distribution enables independent scaling, geographic placement, and team autonomy for large systems, it introduces **partial failures, network latency, eventual consistency, and significant operational complexity**.

A Senior Software Quality Engineer serves two equally important roles here:
1. **Prevent premature distribution** when a simpler monolith fits the actual requirements.
2. **Evaluate distributed correctness rigorously** when the system genuinely is distributed.

---

## Guarding Against Unjustified Distribution (Overengineering)

Do **not** recommend microservices, Kubernetes, distributed caches (Redis), message brokers (Kafka/RabbitMQ), or service meshes unless actual requirements demonstrate the need.

### Warning Signs of Premature Distribution
- Splitting a 3-developer product into 8 microservices with shared database tables or synchronous chains of HTTP calls ("distributed monolith").
- Introducing Kafka/Redis/Kubernetes for low-traffic apps where a single database + background worker process handles load effortlessly.
- Breaking ACID transaction guarantees across services only to reimplement fragile two-phase compensation logic by hand.

### Consolidating an Existing Premature Distributed Monolith
When evaluating an already-overengineered small system (e.g., multiple microservices sharing one relational DB with custom Saga/Kafka sync tables), recommend **incremental consolidation** rather than piling on more distributed machinery: collapse tightly coupled services into modular boundaries inside a single deployable monolith and replace custom compensation tables with local database ACID transactions.

### When Distribution Is Justified
- Distinct workloads have wildly different scaling, hardware, or security/compliance isolation profiles (e.g., untrusted sandboxed code execution or GPU inference separated from core API).
- Multiple autonomous teams genuinely collide on deployment pipelines or release cadences at scale.
- External service integrations or multi-region availability requirements inherently cross network boundaries.

---

## Evaluating Real Distributed Systems

When reviewing an architecture that legitimately spans multiple services or external systems, focus on the **Fallacies of Distributed Computing** (networks fail, latency is non-zero, clocks drift, delivery is rarely exactly-once):

### 1. Timeouts, Retries, and Backpressure
- **Every network call needs bounded timeouts** (connect + read/overall deadline). Unbounded calls exhaust worker pools and cascade failures across services.
- **Retries require idempotency and jittered exponential backoff:** Blindly retrying non-idempotent writes creates duplicate orders or charges; immediate tight retries amplify outages ("retry storms").
- **Load shedding / bounded queues:** Unbounded in-memory queues turn transient slowdowns into out-of-memory crashes.

### 2. Delivery Guarantees and Idempotency
In real networks and message brokers, delivery is typically **at-least-once**, not exactly-once:
- Consumers and webhook/RPC handlers must tolerate **duplicate messages and out-of-order arrival** via idempotency keys, unique database constraints, or state-version checks.

### 3. Data Consistency Across Boundaries
- Cross-service operations lack single-database ACID transactions.
- **Dual-write hazard:** Writing to a database and immediately publishing to a message broker in separate calls creates inconsistency if the process crashes between the two steps. Use transactional outbox patterns or idempotent reconciliation when consistency matters.
- **Eventual consistency UX:** Verify callers and UI tolerate replication/event lag rather than assuming immediate read-after-write visibility across services.

### 4. Contract Evolution and Observability
- Deployments across services are rarely atomic; message schemas and RPC payloads must remain **backward/forward compatible** across rolling deploys.
- Propagate **correlation/trace IDs** across HTTP headers and message metadata so failures can be traced across service hops.

---

## How to Investigate Distributed Architectures

1. **Challenge the boundary first:** Ask *why* the boundary exists. Is each service independently deployable with its own data store, or do services share a DB and deploy in lockstep?
2. **Trace failure paths across hops:** What happens if Service B is slow (5s), returns `503`, or processes a request twice? What happens if a DB commit succeeds and the queue publish fails?
3. **Check timeout budgets:** Ensure upstream deadlines exceed downstream timeouts plus retry budgets (`gateway timeout > service A timeout > service B timeout`), otherwise callers cancel while downstream work keeps churning.
4. **Inspect shared state assumptions:** Look for in-memory rate limits, in-memory sessions, or local file storage on horizontally scaled stateless replicas.

---

## Practical Example: Dual-Write Hazard vs. Outbox / Atomic Persistence

### Flawed Implementation (Non-Atomic Dual Write)

```python
def complete_payment(db, broker, payment_id):
    db.execute("UPDATE payments SET status = 'PAID' WHERE id = %s", (payment_id,))
    db.commit()
    # Process crash or broker outage here leaves payment PAID with no fulfillment event!
    broker.publish("payment.completed", {"payment_id": payment_id})
```

**Why it is flawed:** If `broker.publish(...)` fails or the worker crashes after `db.commit()`, the payment is marked `PAID` while downstream fulfillment never receives the event. Swapping the order (`publish` before `commit`) causes the reverse bug: phantom events for rolled-back payments.

### Improved Implementation (Transactional Outbox Pattern)

```python
def complete_payment(db, payment_id):
    with db.transaction():
        updated = db.execute(
            "UPDATE payments SET status = 'PAID' WHERE id = %s AND status = 'PENDING'",
            (payment_id,),
        )
        if updated.rowcount == 1:
            db.execute(
                "INSERT INTO outbox_events (event_type, payload) VALUES (%s, %s)",
                ("payment.completed", json.dumps({"payment_id": payment_id})),
            )
```

*(A separate relay worker polls/streams `outbox_events` and publishes with at-least-once delivery; consumers deduplicate using `payment_id` / event ID.)*

**Why it is appropriate:** Payment state and event intent commit atomically in one local ACID transaction, eliminating dual-write drift while keeping state guards (`status = 'PENDING'`) idempotent. *(Note: For a simple single-app system that doesn't actually need a message broker, invoking the next step directly within the same transaction or DB-backed job table is simpler still—only adopt the outbox relay when cross-service messaging truly exists.)*

**How to verify:** Simulate broker unavailability during `complete_payment`, confirm `outbox_events` still records the event atomically, and verify the relay publishes and marks it dispatched once the broker recovers without duplicating side effects on consumer retry.

---

## Common False Positives

- **Flagging a monolith for lacking horizontal auto-scaling, service discovery, or distributed tracing:** A single well-indexed database and stateless web process often serves thousands of requests/sec without distributed infrastructure.
- **Demanding distributed sagas when everything lives in one relational database:** Use normal ACID transactions whenever data resides in the same database instance.
- **Critiquing eventual consistency in non-critical async flows (analytics, search indexing, email notifications):** Eventual consistency is an intentional, healthy trade-off when immediate consistency isn't required.

---

## Related References

- [application-architecture.md](./application-architecture.md) — Evaluating monolithic vs. distributed architectural fit.
- [backend-quality.md](./backend-quality.md) — Timeouts, resource limits, and request-vs-background separation.
- [api-design.md](./api-design.md) — Backward-compatible contracts and idempotency semantics.
