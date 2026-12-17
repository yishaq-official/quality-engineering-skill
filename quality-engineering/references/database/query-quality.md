# Query Quality

## Purpose and Scope

Query quality covers **query safety (injection resistance), query efficiency (avoiding scans and N+1 loops), and connection management** across both relational SQL and non-relational NoSQL drivers/ORMs.

---

## 1. Query Safety: SQL and NoSQL Injection

### Relational SQL Parameterization
- Always pass runtime values via **bound parameters / prepared statements** (`$1`, `?`, `:name`) or safe ORM builders. Never interpolate variables into SQL strings (`f"... WHERE id = {user_id}"`).
- **Identifiers cannot be parameterized:** Table names, column names, and `ASC`/`DESC` sort directions must be mapped through strict static allowlists (`SORT_COLUMNS = {"created_at": "created_at", "name": "name"}`) before interpolation.
- Watch for raw query escape hatches inside ORMs (`sequelize.literal`, `knex.raw`, Django `.extra()` / `RawSQL`, Prisma `$queryRawUnsafe`, SQLAlchemy `text()` with string formatting).

### Non-Relational (NoSQL) Operator Injection
NoSQL databases are **not immune to injection**. In JavaScript/Python document APIs (e.g., MongoDB), passing raw parsed JSON objects directly into query filters allows attackers to inject query operators (`$ne`, `$gt`, `$regex`, `$where`):

```javascript
// FLAWED: if req.body.password is { "$ne": "" }, login matches any user!
const user = await users.findOne({ email: req.body.email, passwordHash: ... });
const found = await users.findOne({ resetToken: req.body.token });
```

- **Defense:** Validate input schemas strictly so fields expecting strings/primitives reject objects/arrays (e.g., Zod `z.string()`, explicit `String(...)` / type guards), and avoid `$where` JavaScript execution operators completely.
- **Relational dynamic filter unpacking:** In Python/Django or similar ORMs, never unpack unvalidated client dicts into `.filter(**request.GET.dict())`—`__` relation-traversal lookups (`owner__password_hash__startswith`) can leak sensitive related fields or bypass intended filters.
- **Multi-tenant MongoDB/Mongoose traps:** Avoid `Model.findById(id)`, `findByIdAndUpdate(id, ...)`, or `findByIdAndDelete(id)` on tenant-owned collections—they filter solely by `_id` and omit `orgId`. Prefer `findOne({ _id: id, orgId })` / `findOneAndUpdate({ _id: id, orgId }, ...)`, ensure `aggregate()` pipelines begin with `$match: { orgId }`, and verify Mongoose query hooks apply uniformly across all query methods.

For broader injection threat context, see [application-security.md](../security/application-security.md).

---

## 2. Query Efficiency and Access-Pattern Anti-Patterns

### N+1 Query Problems (SQL and NoSQL)
**Mechanism:** Fetching `N` parent records in 1 query, then looping in application code to run `1` query per parent (`1 + N` round trips). Common in ORMs with lazy loading (`order.customer.email` inside a loop) *and* in NoSQL when resolving referenced IDs individually (`Promise.all(orders.map(o => users.findById(o.userId)))` or N sequential `GetItem` calls).

- **Remediation:** Eager load / `JOIN` / batch fetch (`WHERE id IN (...)`, ORM `include`/`select_related`/`prefetch_related`, MongoDB `$in` lookup, DynamoDB `BatchGetItem`).

### Unbounded Queries and Full Scans
- **Unbounded reads:** Querying without `LIMIT` / pagination (`find().toArray()`, `.all()`) risks OOM crashes as data grows.
- **Full scans:**
  - SQL: Leading-wildcard `LIKE '%term%'`, wrapping indexed columns in functions (`WHERE LOWER(email) = $1` without an expression index), or missing indexes on large join/filter columns.
  - MongoDB: `COLLSCAN` on large collections, unanchored regex `/term/`, or `$where`.
  - DynamoDB: Using `Scan` instead of `Query` on production request paths.
  - Redis: Running `KEYS *` or `FLUSHALL` in application code—`KEYS *` blocks Redis's single-threaded command loop for `O(N)` keys! Use cursor-based `SCAN` with `COUNT` instead.

### Deep Offset Pagination
`OFFSET 50000 LIMIT 50` forces the database to scan and discard 50,000 rows. Use keyset/cursor pagination (`WHERE (created_at, id) < ($cursor_ts, $cursor_id) ORDER BY created_at DESC, id DESC LIMIT 50`) for large, active datasets (see [api-design.md](../architecture/api-design.md)).

### Over-Fetching Columns/Attributes
Select only needed columns/projections (`SELECT id, title` or MongoDB projection `{ passwordHash: 0 }` / explicit allowlist projection) rather than `SELECT *` on wide tables containing large text/JSON/binary blobs.

---

## 3. Connection Pool and Lifecycle Hygiene

- **Reuse pools:** Instantiate DB pools (`pg.Pool`, SQLAlchemy engine, `MongoClient`, `go sql.DB`) once at startup/module scope—never open and close a new client connection per HTTP request.
- **Keep transactions short:** Never perform slow external HTTP calls, email sending, or user waits while holding an open database transaction/connection, or the connection pool will exhaust under load.
- **Serverless / edge nuance:** Short-lived serverless functions can overwhelm traditional SQL connection limits; account for connection pooling proxies (PgBouncer/RDS Proxy) or HTTP/data-API drivers when applicable.

---

## How to Investigate Query Quality

1. **Search for raw queries and unvalidated filter objects:** Check raw SQL helpers, template literals inside queries, and MongoDB/ORM `.find(req.query)` / `.findOne(req.body)` calls.
2. **Trace list/detail loops:** Inspect loops over query results—do they trigger lazy ORM property accesses or nested `await db...` queries?
3. **Verify query bounds and sorting:** Check `LIMIT` enforcement, sort-column allowlists, Redis `KEYS`, and DynamoDB `Scan` calls.
4. **Inspect DB client initialization:** Confirm clients/pools are shared singletons with configured timeouts and closed on graceful shutdown.

---

## Practical Example: NoSQL Operator Injection & N+1 Query

### Flawed Implementation (Node.js / MongoDB)

```javascript
app.post("/api/invoices/search", requireAuth, async (req, res) => {
  // 1. req.body.status could be { "$ne": null }, bypassing intended filter or leaking regex DoS!
  const invoices = await db.collection("invoices")
    .find({ orgId: req.user.orgId, status: req.body.status })
    .toArray(); // 2. Unbounded!

  // 3. N+1 lookup per invoice
  for (const inv of invoices) {
    inv.customer = await db.collection("customers").findOne({
      _id: inv.customerId,
      orgId: req.user.orgId,
    });
  }
  res.json(invoices);
});
```

### Improved Implementation (Node.js / MongoDB)

```javascript
const SearchSchema = z.object({
  status: z.enum(["DRAFT", "OPEN", "PAID"]),
  limit: z.number().int().min(1).max(100).default(25),
  cursorId: z.string().optional(),
});

app.post("/api/invoices/search", requireAuth, async (req, res) => {
  const { status, limit, cursorId } = SearchSchema.parse(req.body);
  const filter = { orgId: req.user.orgId, status };
  if (cursorId) filter._id = { $lt: new ObjectId(cursorId) };

  const invoices = await db.collection("invoices")
    .find(filter, { projection: { id: 1, totalCents: 1, status: 1, customerId: 1 } })
    .sort({ _id: -1 })
    .limit(limit)
    .toArray();

  const customerIds = [...new Set(invoices.map((i) => i.customerId))];
  const customers = customerIds.length
    ? await db.collection("customers")
        .find({ _id: { $in: customerIds }, orgId: req.user.orgId }, { projection: { name: 1 } })
        .toArray()
    : [];
  const byId = new Map(customers.map((c) => [String(c._id), c]));

  res.json(invoices.map((inv) => ({ ...inv, customer: byId.get(String(inv.customerId)) ?? null })));
});
```

**Why it is appropriate:** Eliminates NoSQL operator injection via strict enum schema validation, bounds results with cursor pagination, projects only needed fields, and collapses `N+1` customer lookups into a single tenant-scoped `$in` batch query.

**How to verify:** Test passing `{ "status": { "$ne": "DRAFT" } }` (returns `400`), test pagination with `limit=101` (rejected), and verify query count remains `<= 2` regardless of invoice count.

---

## Common False Positives

- **Flagging `Prisma.$queryRaw` or `sql` tagged templates as SQL injection:** Tagged template literals in Prisma (`Prisma.sql`), `postgres.js`, and `slonik` compile to parameterized queries—only `$queryRawUnsafe` or string concatenation is unsafe.
- **Flagging `N+1` inside a bounded config loader returning 3–5 fixed items:** Prioritize N+1 issues proportional to actual row cardinality and call frequency.
- **Demanding cursor pagination on small internal dropdowns:** Bounded `LIMIT` offset queries are fine on small, low-churn tables.

---

## Related References

- [database-design.md](./database-design.md) — Schema design, key choice, and index selection.
- [authorization.md](../security/authorization.md) — Multi-tenant query and cache isolation boundaries.
- [application-security.md](../security/application-security.md) — Broader injection threat models and trust boundaries.
- [api-design.md](../architecture/api-design.md) — Pagination contracts and bounded API responses.
