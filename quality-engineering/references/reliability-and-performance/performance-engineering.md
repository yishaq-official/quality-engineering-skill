# Performance Engineering

## Purpose and Scope

Performance engineering keeps latency, throughput, and memory consumption within **practical, user- and cost-appropriate bounds**.

**Core discipline:** Distinguish **demonstrated or structural bottlenecks** (unbounded queries, `O(N^2)` scans over large inputs, full-file memory buffering, sequential network waterfalls) from **theoretical micro-optimizations**. Never recommend caching layers, Redis clusters, or complex lock-free code prematurely.

---

## High-Impact Performance Areas

### 1. Algorithmic and Structural Complexity
- Watch for accidental `O(N^2)` work in hot paths: nested loops matching two arrays by ID (`for a in listA: for b in listB: if a.id == b.a_id`) instead of building an `O(1)` `Map`/`dict`/`Set` lookup (`O(N)`).
- Avoid recompiling heavy regular expressions or re-reading static config/template files inside tight request loops.

### 2. Database and Network I/O Dominance
In most web and business applications, I/O latency dwarfs CPU arithmetic:
- **Database efficiency:** Eliminate N+1 loops, unbounded queries, and full collection/table scans (see [query-quality.md](../database/query-quality.md)).
- **Parallelize independent I/O:** Sequential `await fetchA(); await fetchB();` adds latencies serially when `Promise.all` / `asyncio.gather` / bounded worker fan-out can run independent calls concurrently.
- **Payload sizes & pagination:** Bound list endpoints and project only needed columns/fields (see [api-design.md](../architecture/api-design.md)).

### 3. Memory and Resource Management
- **Stream large payloads:** Reading entire 500 MB uploads or CSV exports into a single string/buffer causes memory spikes and OOM crashes under concurrent requests; stream chunks instead.
- **Avoid unbounded in-memory caches:** Storing ever-growing entries in a module-level `Map`/`dict` without max-size eviction or TTL creates a slow memory leak.

### 4. Caching Proportionality and Hazards
Only introduce caching when read amplification or expensive computation justifies it—and verify:
- **Invalidation strategy:** How stale data expires or updates when underlying records mutate.
- **Tenant/auth isolation:** Cache keys **must** include `tenantId` / `userId` / role scope whenever cached responses vary by caller; never cache personalized or private responses in shared public caches (`Cache-Control: private` or `no-store`).
- **Stampede protection:** Hot expired keys under high concurrency can overwhelm the DB if thousands of requests miss simultaneously.

### 5. Runtime-Specific Hot Spots
- **Node.js / Python `asyncio`:** Keep synchronous CPU work (large JSON transforms, image processing, sync crypto/compression) off the request event loop (see [backend-quality.md](../architecture/backend-quality.md)).
- **Frontend rendering:** Avoid unnecessary full-tree re-renders, unvirtualized multi-thousand-row DOM tables, and oversized JS bundles (see [frontend-quality.md](../architecture/frontend-quality.md)).

---

## How to Investigate Performance

1. **Follow the slowest boundaries first:** Look at database queries inside loops, unbounded `SELECT`/`find()`, sequential external HTTP calls, and large file/payload handling before inspecting micro-level syntax.
2. **Estimate real data cardinality:** An `O(N^2)` loop over 5 configuration items runs in microseconds; over 50,000 user records it stalls the server. Always evaluate complexity relative to expected `N`.
3. **Check memory growth paths:** Look for global caches, accumulating event listeners, or `.toArray()`/`.fetchall()` on unbounded tables.

---

## Practical Example: `O(N^2)` Join + Sequential I/O vs. Indexed Lookup + Bounded Parallelism

### Flawed Implementation (TypeScript)

```typescript
async function buildDashboard(userIds: string[]) {
  const users = await db.users.findAll(); // loads ALL users unbounded
  const profiles = await db.profiles.findAll();
  const summaries = [];

  for (const id of userIds) {
    const user = users.find((u) => u.id === id);       // O(N) linear scan inside loop!
    const profile = profiles.find((p) => p.userId === id); // O(N) linear scan inside loop!
    const metrics = await fetchExternalMetrics(id);    // sequential HTTP waterfall!
    summaries.push({ user, profile, metrics });
  }
  return summaries;
}
```

### Improved Implementation (TypeScript)

```typescript
async function buildDashboard(userIds: string[]) {
  if (userIds.length === 0) return [];

  const [users, profiles] = await Promise.all([
    db.users.findByIds(userIds),
    db.profiles.findByUserIds(userIds),
  ]);
  const userById = new Map(users.map((u) => [u.id, u]));
  const profileByUserId = new Map(profiles.map((p) => [p.userId, p]));

  // Bounded concurrency prevents overwhelming external metrics API
  const metricsList = await mapWithConcurrency(userIds, 5, (id) => fetchExternalMetrics(id));

  return userIds.map((id, idx) => ({
    user: userById.get(id) ?? null,
    profile: profileByUserId.get(id) ?? null,
    metrics: metricsList[idx],
  }));
}
```

**Why it is appropriate:** Scopes DB fetches strictly to `userIds`, eliminates `O(N^2)` linear scans via `Map` lookups (`O(N)`), and executes external metric fetches concurrently with a bounded limit (`5`) to avoid exhausting sockets or tripping upstream rate limits.

---

## Common False Positives

- **Micro-optimizing cold/small paths (`for` vs. `.map()`, string concat of 3 items):** Readability matters far more than nanoseconds on non-hot paths.
- **Recommending Redis caching before optimizing missing indexes or N+1 queries:** Fix underlying query inefficiency first; caching over bad queries hides bugs and adds stale-data risk.
- **Adding `useMemo`/`React.memo` around every trivial component:** Memoization has its own memory/comparison overhead and clutters code when rendering is already fast.

---

## Related References

- [query-quality.md](../database/query-quality.md) — Query efficiency, N+1 elimination, and connection pooling.
- [scalability-and-concurrency.md](./scalability-and-concurrency.md) — Concurrency limits, stateless scaling, and contention.
- [backend-quality.md](../architecture/backend-quality.md) — Streaming and non-blocking execution.
