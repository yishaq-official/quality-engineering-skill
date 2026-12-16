# Data Integrity

## Purpose and Scope

Data integrity ensures stored data remains **accurate, structurally valid, consistent with invariants, and durable** even under application bugs, partial failures, or concurrent requests. Application-layer checks alone are fragile when multiple endpoints, background jobs, or scripts touch the same datastore.

---

## Enforcing Integrity in Relational vs. Non-Relational Systems

### 1. Relational Constraints (Database-Enforced Last Line of Defense)
In SQL databases, enforce core invariants directly in the schema whenever possible:
- **`NOT NULL`:** Prevents silent nulls in required fields (`tenant_id`, `status`, `created_at`).
- **`UNIQUE` constraints / partial unique indexes:** Prevents duplicate accounts, duplicate external event IDs, or two active default records (`CREATE UNIQUE INDEX ... ON cards (user_id) WHERE is_default = true`). Application `SELECT` + `INSERT` checks without `UNIQUE` constraints fail under race conditions!
- **`FOREIGN KEY` constraints:** Enforces referential integrity across tables with deliberate delete semantics (`RESTRICT`/`NO ACTION` for audit/financial records vs. `CASCADE` only when child deletion is truly intended).
- **`CHECK` constraints:** Enforces domain invariants (`quantity > 0`, `amount_cents >= 0`, `discount_percent BETWEEN 0 AND 100`, `ends_at > starts_at`).

### 2. Non-Relational Data Integrity (Application + Engine Guardrails)
Most NoSQL engines omit cross-collection foreign keys and strict column types by default, shifting more responsibility to disciplined patterns:

- **Document Schema Validation:** In MongoDB, enable collection-level JSON Schema validation (`validator: { $jsonSchema: ... }`, `validationLevel: "strict"`) to prevent malformed documents from scripts or mismatched service versions—note that schema validation is also enforced during multi-document transactions. In Firestore/DynamoDB, enforce strict boundary validation before writes and in security rules where applicable.
- **Unique Indexes / Sentinel Items:** MongoDB supports unique indexes (`{ email: 1 }, { unique: true }`—remember sparse/partial filters for optional fields so two `null` values don't collide). In DynamoDB, enforce uniqueness on non-primary attributes using a transactional sentinel item (`TransactWriteItems` inserting both the user item and a `UNIQUE#email#<val>` lock item).
- **Managing Denormalized Drift:** Whenever NoSQL documents duplicate mutable data (e.g., author's `displayName` cached on posts), verify whether stale copies are acceptable eventual consistency, or ensure an authoritative update/outbox propagation path exists—and never denormalize *security-critical* attributes (like `role` or `isActive`) onto cached records without strict invalidation.
- **Cache vs. Durable Store Discipline (Redis):** Redis with default ephemeral or `no-fsync`/LRU eviction settings is a **cache**, not a durable system of record. Never store authoritative financial balances, primary user records, or non-reconstructible state exclusively in Redis unless durability (AOF `appendfsync`, `noeviction`, replication) is explicitly engineered and verified.

---

## Data Types, Precision, and Time Discipline

- **Monetary and high-precision quantities:** Never store currency or exact decimal quantities in IEEE-754 binary floating-point types (`FLOAT`, `DOUBLE`, JS `number` floats) where `0.1 + 0.2 !== 0.3`. Use integer minor units (`amount_cents` / `BIGINT`) or fixed-point `DECIMAL`/`NUMERIC(p, s)` (in MongoDB, `Decimal128` or integer minor units).
- **Timestamps and time zones:** Store timestamps in UTC (`TIMESTAMPTZ` in PostgreSQL, ISO-8601 UTC `Z` or epoch milliseconds) and convert to user time zones at presentation boundaries.
- **Case-insensitive uniqueness:** In PostgreSQL/MongoDB, `User@Example.com` and `user@example.com` are distinct strings unless normalized/lowercased or indexed with case-insensitive collation/`citext`.

---

## How to Investigate Data Integrity

1. **Compare application invariants against database schemas:** If code assumes emails are unique, balances cannot go negative, or orders belong to existing users, check whether `UNIQUE`, `CHECK`, `NOT NULL`, `FOREIGN KEY`, or NoSQL validation rules actually enforce them.
2. **Look for soft-delete traps:** If records use `deleted_at`, check whether `UNIQUE (email)` blocks re-registering after soft deletion, or whether queries forget `WHERE deleted_at IS NULL`.
3. **Inspect multi-collection / NoSQL write paths:** When an operation updates two documents or deletes a parent record, trace what happens to references and denormalized copies on failure or deletion.
4. **Note backup/restoration limits honestly:** Presence of DB migrations or backup scripts does not prove recoverability; actual restoration verification is a deployment-level requirement.

---

## Practical Example: Application-Only Check & Float Money vs. Schema Invariants

### Flawed Implementation (SQL / ORM)

```sql
CREATE TABLE wallets (
  id SERIAL PRIMARY KEY,
  user_id INT,            -- nullable, no FK, no unique constraint!
  balance DOUBLE PRECISION -- float drift & negative balances allowed!
);
```

Paired with application code:
```python
if wallet.balance >= amount:
    wallet.balance -= amount
```

**Why it is flawed:** Binary `DOUBLE PRECISION` introduces rounding errors on currency; missing `CHECK (balance >= 0)` permits concurrent requests to drive `balance` negative; missing `UNIQUE` / `FOREIGN KEY` allows orphan or duplicate wallets per user.

### Improved Implementation (PostgreSQL)

```sql
CREATE TABLE wallets (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id BIGINT NOT NULL UNIQUE REFERENCES users(id) ON DELETE RESTRICT,
  balance_cents BIGINT NOT NULL DEFAULT 0 CHECK (balance_cents >= 0),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

Paired with an atomic guarded update (`UPDATE wallets SET balance_cents = balance_cents - %s WHERE user_id = %s AND balance_cents >= %s`).

**Why it is appropriate:** Prevents currency float drift, guarantees one wallet per valid user, prevents orphaned financial records on accidental user deletion, and enforces non-negative balance at the engine level even under race conditions.

**How to verify:** Test inserting a negative balance (`CHECK` violation), duplicate `user_id` (`UNIQUE` violation), nonexistent `user_id` (`FK` violation), and concurrent debits exceeding available balance.

---

## Common False Positives

- **Flagging missing foreign keys in MySQL/Postgres when the column intentionally references an external system ID (e.g., `stripe_customer_id`) or cross-service entity:** Foreign keys can only enforce intra-database references.
- **Demanding relational `FOREIGN KEY` constraints in MongoDB or DynamoDB:** Those engines enforce referential integrity through application invariants, transactions, or cleanup jobs rather than DDL foreign keys.
- **Flagging `FLOAT` for genuinely continuous scientific/sensor/coordinate data (`latitude`, `temperature`):** Floating point is appropriate for continuous measurements—only flag it for exact decimal quantities like currency or accounting ledgers.

---

## Related References

- [database-design.md](./database-design.md) — Schema modeling, normalization vs. embedding, and keys.
- [transactions-and-concurrency.md](./transactions-and-concurrency.md) — Preventing race conditions, lost updates, and partial writes.
- [query-quality.md](./query-quality.md) — Safe and efficient data access patterns.
