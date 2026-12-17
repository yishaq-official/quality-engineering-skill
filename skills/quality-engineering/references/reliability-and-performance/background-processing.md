# Background Processing

## Purpose and Scope

Background processing decouples **slow, retryable, or bursty work** (sending emails, generating exports, processing webhooks, resizing media, billing renewals) from synchronous user-facing request/response cycles.

Keep queue technology **proportional**: a simple database-backed job table or lightweight in-process async task fits modest workloads; dedicated message brokers (SQS, RabbitMQ, Redis/BullMQ, Kafka) are justified only when throughput, durability, or independent worker scaling genuinely requires them.

---

## Essential Background Job Guarantees

### 1. Design Every Job to Be Idempotent
Real job runners and queues deliver **at-least-once**—workers crash after executing side effects before acknowledging the job, or visibility timeouts expire during slow runs.
- Protect handlers with idempotency keys, conditional state transitions (`WHERE status = 'PENDING'`), or unique database constraints so running the same job twice does not double-charge, double-email, or corrupt totals.

### 2. Pass References, Not Stale Snapshots
Enqueue small immutable identifiers (`{ "orderId": 42 }`) rather than large mutable payloads (`{ "order": { ... } }`). When the worker executes minutes later (or retries), it reads fresh authoritative state from the database—and checks whether the order was cancelled in the meantime!

### 3. Bounded Retries, Backoff, and Dead-Letter Handling
- Configure **max retry attempts** with exponential backoff + jitter—never retry infinitely or immediately on permanent failures (like invalid schema or `404` missing entity).
- Route exhausted jobs to a **dead-letter queue (DLQ) or `failed` status** with failure diagnostics and alerting so poison-pill messages do not starve valid jobs.

### 4. Execution Timeouts and Visibility Deadlines
- Every job handler needs timeouts on its internal I/O calls.
- Ensure job execution time fits comfortably inside the queue's lock/visibility timeout (or renew heartbeats for long jobs) so a still-running job is not re-dispatched to a second worker concurrently.

### 5. Transactional Enqueue Safety
Avoid enqueuing a background job *before* the database transaction commits (worker wakes up before the row is visible!) or losing jobs if enqueue fails after DB commit. Either enqueue after verified commit with reconciliation, or persist the job inside the **same database transaction** (transactional outbox / DB job table).

### 6. Graceful Worker Shutdown
On `SIGTERM`/`SIGINT`, stop pulling new jobs, let active in-flight jobs finish within a grace period (or roll back cleanly), and close DB/queue connections.

---

## How to Investigate Background Processing

1. **Identify slow synchronous work that shouldn't block HTTP:** Look for SMTP calls, PDF generation, bulk CSV imports, or multi-webhook fan-outs inside request handlers.
2. **Inspect existing worker/cron handlers:** Check whether handlers handle duplicate delivery safely, validate state preconditions (`status == 'PENDING'`), bound retries, and set timeouts.
3. **Trace enqueue-vs-commit ordering:** Check whether jobs are dispatched *inside* an uncommitted DB transaction.
4. **Check DB-backed queues for locking races:** SQL job queues should claim rows atomically (`UPDATE ... WHERE id = (SELECT id ... FOR UPDATE SKIP LOCKED LIMIT 1)`), never `SELECT` then `UPDATE`.

---

## Practical Example: Non-Idempotent Pre-Commit Enqueue vs. Safe Transactional Job

### Flawed Implementation (Python / Celery-style)

```python
def approve_payout(db, payout_id: int):
    payout = db.get(Payout, payout_id)
    payout.status = "APPROVED"
    # Bug 1: Enqueued BEFORE commit! Worker may run before DB commits or even if commit fails.
    send_bank_transfer_task.delay(payout_id, payout.amount_cents)
    db.commit()
```

And inside the worker:
```python
def send_bank_transfer_task(payout_id: int, amount_cents: int):
    # Bug 2: No state guard or idempotency key -> worker retry sends money twice!
    bank_api.transfer(payout_id, amount_cents)
```

### Improved Implementation (Atomic Claim + Idempotency Key)

```python
def approve_payout(db, payout_id: int):
    with db.begin():
        payout = db.execute(
            select(Payout).where(Payout.id == payout_id, Payout.status == "PENDING").with_for_update()
        ).scalar_one()
        payout.status = "APPROVED"
        # Persist job intent atomically in the same DB transaction (outbox / job table)
        db.add(OutboxJob(kind="BANK_TRANSFER", dedupe_key=f"payout:{payout_id}", payload={"payout_id": payout_id}))
```

And inside the worker:
```python
def process_bank_transfer(db, payout_id: int):
    # Atomically transition APPROVED -> PROCESSING before calling external bank API
    updated = db.execute(
        update(Payout)
        .where(Payout.id == payout_id, Payout.status == "APPROVED")
        .values(status="PROCESSING")
    )
    db.commit()
    if updated.rowcount == 0:
        return  # Already processed or cancelled; safe idempotent exit

    bank_api.transfer(payout_id=payout_id, idempotency_key=f"payout:{payout_id}", timeout=10.0)
```

**Why it is appropriate:** Eliminates pre-commit race conditions via atomic outbox persistence, verifies current state before payout execution, guards duplicate runs via atomic state transition + bank idempotency key, and bounds external API wait time.

---

## Common False Positives

- **Demanding Redis/RabbitMQ/Kafka when a lightweight `FOR UPDATE SKIP LOCKED` Postgres job table or `FastAPI BackgroundTasks` (for non-critical fire-and-forget work) already meets needs:** Evaluate durability and throughput requirements first.
- **Flagging cron jobs that legitimately re-compute idempotent daily aggregates as missing a DLQ:** Match failure handling to job criticality.

---

## Related References

- [resilience-and-fault-tolerance.md](./resilience-and-fault-tolerance.md) — Retry/backoff math, timeouts, and fault isolation.
- [transactions-and-concurrency.md](../database/transactions-and-concurrency.md) — `FOR UPDATE SKIP LOCKED` and atomic state transitions.
- [distributed-systems.md](../architecture/distributed-systems.md) — Outbox patterns across service boundaries.
