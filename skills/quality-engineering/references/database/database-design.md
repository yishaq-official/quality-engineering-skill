# Database Design

## Purpose and Scope

Database design determines **how application data is modeled, indexed, evolved, and accessed across time**. Evaluating database quality requires understanding the actual database engine—whether **relational** (PostgreSQL, MySQL, SQLite) or **non-relational** (MongoDB, DynamoDB, Redis, Cassandra, Firestore)—and judging choices against real query patterns, consistency needs, and scale.

Never enforce relational normalization mechanically onto a document/wide-column store, and never treat a NoSQL database as an excuse for zero schema discipline.

---

## Modeling Paradigms: Relational vs. Non-Relational

### 1. Relational Modeling (SQL)
Relational databases optimize for **data consistency, ad-hoc querying, and expressive joins**:
- **Normalization (1NF–3NF):** Store each authoritative entity once and link via foreign keys to avoid update anomalies (e.g., changing a user's email in one place updates it everywhere).
- **Appropriate denormalization:** Intentional, justified exceptions—such as snapshotting `unit_price` and `shipping_address` onto an `order_items` or `invoices` row (where historical state *must not* mutate if the catalog/profile changes later), or maintaining a materialized counter/read view for measured hot paths.
- **Semi-structured columns (`JSONB`):** Appropriate for genuinely variable metadata (webhook payloads, user UI preferences); avoid hiding core relational foreign keys, searchable attributes, or financial columns inside opaque JSON blobs unless indexed and justified.

### 2. Non-Relational Modeling (NoSQL)
Non-relational databases trade general-purpose joins for **horizontal partitioning, flexible document structures, or low-latency access patterns**—which means modeling starts from **access patterns**, not entity-relationship diagrams alone:

- **Document Stores (MongoDB, Firestore):**
  - *Embed* tightly coupled sub-objects read/written together with bounded cardinality (e.g., an order's line items).
  - *Reference* entities that grow unboundedly or are shared/updated independently (e.g., user comments, audit logs, organization members). **Unbounded embedded arrays** hit document size caps (16 MiB BSON in MongoDB, 1 MiB in Firestore) and cause expensive document rewrites and index churn.
- **Key-Value / Partitioned Stores (DynamoDB, Cassandra):**
  - Choose partition keys with **high cardinality** and even write distribution (`tenant_id + entity_id` or sharded keys) to avoid hot-partition throttling.
  - Model 1-to-many hierarchies intentionally with composite sort keys and sparse Global Secondary Indexes (GSIs); remember GSIs are typically **eventually consistent** in DynamoDB.
- **In-Memory Key-Value Stores (Redis / Valkey):**
  - Use clear key namespaces (`rate:user:123`, `session:<id>`), and in multi-tenant systems **always bind tenant scope into shared cache keys** (`org:<orgId>:report:<id>`)—otherwise a pre-query cache hit (`report:<id>`) leaks data across tenants even when the underlying DB query is tenant-scoped.
  - Set explicit **TTLs** on cache/ephemeral keys so memory does not fill unboundedly, and match eviction policy (`allkeys-lru` for caches vs. `noeviction` when data loss is unacceptable).

---

## Keys, Indexing, and Schema Evolution

### 1. Primary Keys
- **Auto-increment / Identity integers:** Compact (4–8 bytes), sequential B-tree append locality, great for internal joins—but expose sequential counts if leaked in public URLs without UUID/hashid masking or authorization checks.
- **Random UUIDv4 vs. Time-ordered UUIDv7 / ULID:** UUIDv4 avoids enumeration and requires no central coordinator, but random values fragment B-tree clustered indexes on large write-heavy tables (e.g., MySQL InnoDB). Time-ordered IDs (**UUIDv7**, ULID) preserve append locality while remaining globally unique.

### 2. Indexing Trade-offs
Indexes accelerate reads while slowing writes (`INSERT`/`UPDATE`/`DELETE`) and consuming RAM/storage:
- **Composite index column order matters:** An index on `(tenant_id, status, created_at)` serves `WHERE tenant_id = ? AND status = ?`, or `WHERE tenant_id = ?`, but **not** `WHERE status = ?` alone (equality predicates first, range/sort columns last).
- **Partial & covering indexes:** Useful for hot subsets (e.g., `WHERE deleted_at IS NULL` or `status = 'PENDING'`) without indexing millions of archived rows.
- **Do not suggest indexes blindly:** Check write volume, table size, and actual query predicates first.

### 3. Migration Safety
- **Relational schemas:** Prefer backward-compatible **expand-and-contract** migrations during rolling deploys (add nullable column -> deploy code writing both/new -> backfill -> enforce `NOT NULL`/drop old column). Watch for table-locking `ALTER TABLE` operations on large production tables (e.g., adding defaults with table rewrites in older engines or building non-concurrent indexes in PostgreSQL without `CREATE INDEX CONCURRENTLY`).
- **NoSQL schemas:** Maintain explicit `schemaVersion` fields or tolerant readers so old and new document shapes coexist cleanly during rollouts.

---

## How to Investigate Database Design

1. **Identify the database engine(s) and roles:** Inspect dependencies, ORM schemas (`schema.prisma`, SQLAlchemy models, Django migrations, Mongoose schemas, DynamoDB table definitions), and docker-compose/IaC files.
2. **Check modeling fit:** In SQL, look for missing relationships or business fields buried in unindexed JSON; in document DBs, look for unbounded arrays inside documents; in DynamoDB, inspect partition keys for low-cardinality hot spots (`status = "ACTIVE"` as a partition key!).
3. **Inspect indexes against real queries:** Match existing indexes against `WHERE`, `JOIN`, and `ORDER BY` clauses in application queries.
4. **Inspect migrations:** Look for destructive column drops, missing down-compatibility during zero-downtime deploys, or unindexed foreign keys in high-traffic joins.

---

## Practical Example: Unbounded Embedded Array (MongoDB) vs. Referenced Collection

### Flawed Implementation (Document Store Anti-Pattern)

```javascript
// Single Organization document embeds every audit log entry forever
{
  _id: ObjectId("..."),
  name: "Acme Corp",
  auditLogs: [
    { action: "LOGIN", actorId: "u1", at: ISODate("...") },
    // ... grows indefinitely by thousands per day -> exceeds 16 MiB BSON limit!
  ]
}
```

**Why it is flawed:** Audit events grow without bound. Pushing into an ever-growing array causes repeated document reallocation on disk, slows every `Organization` read/update, and eventually crashes writes once the 16 MiB document limit is reached.

### Improved Implementation (Referenced Collection + Time/Tenant Index)

```javascript
// organizations collection stays small and bounded
{ _id: ObjectId("org_1"), name: "Acme Corp" }

// audit_logs collection stores one document per event, indexed by { organizationId: 1, createdAt: -1 }
{
  _id: ObjectId("..."),
  organizationId: ObjectId("org_1"),
  action: "LOGIN",
  actorId: ObjectId("u1"),
  createdAt: ISODate("2026-01-15T10:00:00Z")
}
```

**Why it is appropriate:** Keeps the parent document small, supports cursor pagination (`createdAt < lastSeen`), scales cleanly with TTL/archival policies, and indexes recent tenant activity efficiently.

**How to verify:** Verify the compound index `{ organizationId: 1, createdAt: -1 }` exists and explain-plan an audit query (`explain("executionStats")`) to confirm an `IXSCAN` rather than a `COLLSCAN`.

---

## Common False Positives

- **Criticizing historical snapshot fields (e.g., `order.unit_price_cents`, `invoice.customer_name`) as "denormalization bugs":** Financial and legal records *must* snapshot point-in-time values rather than joining mutable catalog/profile rows.
- **Demanding 3NF normalization in MongoDB or DynamoDB:** Intentional controlled duplication aligned to read patterns is idiomatic in NoSQL when paired with explicit consistency rules (see [data-integrity.md](./data-integrity.md)).
- **Recommending indexes on tiny configuration tables (10–100 rows):** Sequential scans on tiny tables in memory are often faster than maintaining an index.

---

## Related References

- [data-integrity.md](./data-integrity.md) — Constraints, schema validation, and preventing drift in both SQL and NoSQL.
- [query-quality.md](./query-quality.md) — Query parameterization, N+1 avoidance, and scan elimination.
- [transactions-and-concurrency.md](./transactions-and-concurrency.md) — Isolation levels, conditional writes, and race conditions.
