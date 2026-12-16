# Transactions and Concurrency

## Purpose and Scope

Concurrent requests, retries, and background workers routinely interleave reads and writes. Without proper atomicity, isolation, and conditional-update discipline, applications suffer **race conditions (TOCTOU bugs), lost updates, double-spends, duplicate records, and deadlocks**.

Both relational and non-relational engines provide concurrency primitives—with very different guarantees, failure modes, and performance costs.

---

## 1. Relational Transactions, Isolation Levels, and Locking

### Transaction Boundaries
Wrap logically indivisible multi-statement state changes (e.g., debiting account A and crediting account B, inserting order + order items + decrementing stock) inside a single database transaction so partial failures roll back cleanly.

### Isolation Levels and Anomalies
Standard SQL isolation levels trade concurrency overhead against data anomalies:
- **Read Committed** (default in PostgreSQL): Prevents dirty reads, but two `SELECT`s in one transaction can observe different committed data (**non-repeatable read**), and read-then-write patterns (`balance = select(); update(balance - x)`) suffer **lost updates**.
- **Repeatable Read** (default in MySQL InnoDB; snapshot isolation in PostgreSQL): Transactions read a consistent snapshot. In PostgreSQL, concurrent modification of the same row aborts with **`40001` (`serialization_failure`)**; write skew across *different* rows can still occur unless using `Serializable` or explicit row locks.
- **Serializable:** Highest consistency. PostgreSQL uses Serializable Snapshot Isolation (SSI) and may abort transactions on read/write dependency conflicts (`40001`).

**Critical PostgreSQL rule:** Applications using `Repeatable Read` or `Serializable` **must implement transaction retry loops** around transient `40001` (serialization failure) and `40P01` (deadlock detected) errors, rolling back and retrying the entire transaction from the start with bounded attempts and backoff.

### Pessimistic vs. Optimistic Concurrency Control
- **Atomic single-statement update (often simplest & fastest):**
  `UPDATE inventory SET stock = stock - 1 WHERE sku = $1 AND stock >= 1 RETURNING stock;`
- **Pessimistic locking (`SELECT ... FOR UPDATE` / `FOR UPDATE SKIP LOCKED`):** Locks matching rows until commit. Effective for high-contention serialized updates or DB-backed job queues (`SKIP LOCKED`), but increases lock wait time and deadlock risk if transactions lock multiple rows in inconsistent orders. (Always acquire multi-row locks in deterministic order, e.g., ascending primary key!)
- **Optimistic locking:** Include a `version` integer column and check `WHERE id = $1 AND version = $expected_version`, updating `version = version + 1`. Ideal for multi-step user edits ("edit form opened 5 minutes ago") where holding DB locks across human think-time is unacceptable.

---

## 2. Non-Relational Atomicity and Concurrency

NoSQL databases optimize for single-item/single-document operations first and require explicit patterns for multi-record concurrency:

### MongoDB
- **Single-document atomicity:** Operations on a single document (using atomic operators like `$inc`, `$set`, `$addToSet`, paired with query predicates like `{ _id, balance: { $gte: amount } }`) are atomic without multi-document transactions.
- **Multi-document ACID transactions:** Supported on replica sets and sharded clusters via `session.startTransaction(...)`.
  - Use `readConcern: { level: "snapshot" }` paired with `writeConcern: { w: "majority" }` at the transaction level so committed writes cannot roll back on primary failover.
  - Keep transactions short and bounded; treat them as an exception when modeling cannot co-locate state into one document.

### DynamoDB
- **Optimistic locking (Conditional Writes):** Add a `version` attribute and pass `ConditionExpression: "version = :expected"` (handling `ConditionalCheckFailedException`; use `ReturnValuesOnConditionCheckFailure` to inspect current state without an extra read round-trip). Ideal for low/medium contention single-item updates.
- **Multi-item ACID (`TransactWriteItems`):** Atomically executes up to **100 items** across tables/items, failing with `TransactionCanceledException` on conflicts. Note that DynamoDB transactions consume **2x read/write capacity units** (prepare + commit).
- **Global Tables caveat:** Multi-region DynamoDB Global Tables use **last-writer-wins** replication; conditional writes and optimistic version checks do *not* coordinate globally across regions automatically.

### Redis / Valkey
- Single commands (`INCR`, `DECR`, `SET key val NX EX 30`) and **Lua scripts** execute atomically on a single Redis shard.
- `WATCH` + `MULTI`/`EXEC` implements optimistic compare-and-set.
- **Distributed lock caveat:** TTL-based Redis locks (`SET NX EX`) are **advisory leases**, not infallible mutual exclusion—if a worker pauses (e.g., GC/CPU stall) past the TTL, another worker can acquire the lock unless protected by fencing tokens verified by the downstream datastore.

---

## How to Investigate Concurrency and Race Conditions

1. **Hunt for check-then-act (TOCTOU) patterns:** Look for code that reads a value (`balance`, `stock`, `redeemed_count`, `exists`), checks a condition in Python/JS/Go, and then issues an unconditional `UPDATE` or `INSERT` in a separate query.
2. **Check transaction boundaries around multi-step writes:** Do two related writes commit separately? What happens if step 2 fails or throws?
3. **Verify conflict handling:** If code uses `Serializable`, optimistic versions, or `TransactWriteItems`, inspect `catch` blocks—does it retry safely, return `409 Conflict`, or crash with `500`?
4. **Verify lock duration:** Ensure external HTTP calls (`fetch`, payment APIs, email) never execute *inside* open database transactions or row locks.

---

## Practical Example: Check-Then-Act Race Condition vs. Atomic Conditional Guard

### Flawed Implementation (SQL & NoSQL TOCTOU Race)

```javascript
// Flawed: Two concurrent requests both read stock = 1, pass the check, and oversell to -1!
const product = await db.products.findOne({ _id: productId });
if (product.stock < qty) throw new Error("Out of stock");
await db.products.updateOne({ _id: productId }, { $set: { stock: product.stock - qty } });
```

*(The exact same bug occurs in SQL under Read Committed without `FOR UPDATE` or conditional `WHERE stock >= qty`.)*

### Improved Implementation (Atomic Conditional Update)

**MongoDB:**
```javascript
const updated = await db.products.findOneAndUpdate(
  { _id: productId, stock: { $gte: qty } },
  { $inc: { stock: -qty } },
  { returnDocument: "after" }
);
if (!updated) {
  throw new OutOfStockError(productId);
}
```

**PostgreSQL:**
```sql
UPDATE products
SET stock = stock - $2
WHERE id = $1 AND stock >= $2
RETURNING stock;
```

**Why it is appropriate:** Combines the predicate check (`stock >= qty`) and decrement into a single atomic engine operation—zero TOCTOU window, zero multi-step lock boilerplate, and works cleanly under high concurrency.

**How to verify:** Write a concurrency integration test firing `N` parallel requests (e.g., `Promise.all` / threads) for `qty = 1` when `stock = 1`, asserting exactly 1 succeeds, `N - 1` fail with `OutOfStockError`/`409`, and final `stock === 0`.

---

## Common False Positives

- **Demanding `Serializable` isolation for every read/write endpoint:** `Serializable` adds contention and retry overhead; `Read Committed` paired with atomic conditional `UPDATE ... WHERE`, unique constraints, or targeted row locks handles most workloads safely and faster.
- **Demanding multi-document MongoDB transactions for single-document updates:** Single-document updates in MongoDB are already atomic.
- **Assuming every `SELECT` followed by `UPDATE` in a back-office single-admin flow needs complex distributed locking:** Prioritize concurrency controls by actual concurrent contention and financial/security impact.

---

## Related References

- [data-integrity.md](./data-integrity.md) — Constraints (`CHECK`, `UNIQUE`, `FOREIGN KEY`) supporting concurrency safety.
- [database-design.md](./database-design.md) — Modeling for single-document atomicity vs. relational joins.
- [distributed-systems.md](../architecture/distributed-systems.md) — Cross-service consistency and outbox patterns when a single DB transaction cannot span boundaries.
