# API Security and Integration Quality

## Purpose and Scope

An API is an **exposed security boundary**, not merely a serialization layer. Guided by the **OWASP API Security Top 10 (2023)**, this module covers API-specific attack surfaces: property-level authorization (mass assignment & excessive data exposure), resource consumption/rate limiting, webhook verification, idempotency abuse, and safe consumption of external APIs.

For foundational API schema, pagination, and versioning design, see [api-design.md](../architecture/api-design.md). For core identity and object/function access models, see [authentication.md](./authentication.md) and [authorization.md](./authorization.md).

---

## Key API Security Domains

### 1. Broken Object Property Level Authorization (`API3:2023`)
Combines two classic flaws at the property/field boundary:
- **Mass Assignment (input):** Binding `req.body` directly into ORM `.create(req.body)` or `.update(req.body)` lets attackers set privileged or internal fields (`role: "admin"`, `balance: 9999`, `organizationId`, `emailVerified: true`). Always validate and pick an explicit allowlist of writable fields.
- **Excessive Data Exposure (output):** Serializing raw database models returns sensitive columns (`passwordHash`, `mfaSecret`, `internalNotes`, other users' emails) and relies on the frontend to ignore them. Always project explicit response DTOs.

### 2. Unrestricted Resource Consumption and Business Flow Abuse (`API4:2023`, `API6:2023`)
APIs without resource guards suffer from Denial of Service, brute-forcing, and billing/quota exhaustion (SMS, emails, LLM tokens, PDF rendering):
- Enforce request body size limits, pagination `limit` caps, upload byte limits, and GraphQL query depth/complexity limits.
- Apply **rate limiting** proportional to endpoint sensitivity (stricter on auth, OTP/SMS, password reset, expensive exports, and high-cost AI/third-party calls).
- Protect sensitive business flows (coupon redemption, checkout, ticket reservation, referrals) against automated replay and race conditions.

### 3. Webhook Security and Replay Protection
Inbound webhooks from payment providers, OAuth apps, or SaaS partners arrive on public endpoints and must be authenticated cryptographically:
- **Verify signatures over the exact raw request bytes** (re-serializing parsed JSON often alters whitespace/key order and breaks signatures or masks tampering).
- Use **constant-time comparison** (`crypto.timingSafeEqual`, `hmac.compare_digest`).
- **Replay protection:** Validate signed timestamps (rejecting stale deliveries outside a narrow tolerance window, e.g., 5 minutes) and deduplicate webhook event IDs idempotently.

### 4. Unsafe Consumption of Third-Party APIs (`API10:2023`)
Never treat responses or redirects from external APIs/webhooks as inherently trusted:
- Validate external API responses against expected schemas before persisting or rendering.
- Configure bounded timeouts, status checks, and bounded response sizes; avoid following unvalidated redirects from third-party callbacks into internal networks (SSRF).

### 5. API Idempotency and Retry Safety
State-changing financial or resource-provisioning endpoints (`POST /payments`, `POST /transfers`) should guard against duplicate execution from retries or concurrent requests using server-verified `Idempotency-Key` records scoped to the authenticated actor (never sharing idempotency namespaces across users/tenants!).

---

## How to Investigate API Security

1. **Inspect request binding and response serialization:** Look for `Model.create(req.body)`, `Object.assign(user, req.body)`, Python `setattr()` loops over raw request dicts, `**data`, or returning ORM objects directly (`res.json(user)`).
2. **Check public/webhook routes:** Verify signature verification uses raw payloads, constant-time compare, and timestamp/event-ID replay guards—and check that webhook secrets aren't optional (`if (secret) verify(...)` silently skips verification when env var is missing!).
3. **Check resource bounds:** Inspect auth endpoints, search/export routes, and third-party API callers for missing rate limits, unbounded limits, or missing timeouts.
4. **Check authorization consistency across versions/transports:** Verify deprecated `/v1/` routes, GraphQL mutations, and WebSocket handlers enforce the same authorization rules as current `/v2/` REST endpoints (`API9:2023`).

---

## Practical Example: Mass Assignment & Broken Webhook Verification

### Flawed Implementation (Node.js / Express)

```javascript
// 1. Mass assignment + raw ORM exposure
app.patch("/api/users/me", requireAuth, async (req, res) => {
  await db.user.update({ where: { id: req.user.id }, data: req.body });
  const updated = await db.user.findUnique({ where: { id: req.user.id } });
  res.json(updated);
});

// 2. Weak webhook handler
app.post("/webhooks/stripe", (req, res) => {
  const sig = req.headers["x-signature"];
  const expected = crypto.createHmac("sha256", process.env.WEBHOOK_SECRET)
    .update(JSON.stringify(req.body)).digest("hex");
  if (sig !== expected) return res.status(401).end();
  processWebhookEvent(req.body);
  res.status(200).end();
});
```

**Why it is flawed:**
1. `PATCH /api/users/me` allows setting `role`, `isAdmin`, or `planTier` via `req.body`, and returns the full `user` DB row (including `passwordHash` or internal tokens).
2. Webhook verifies against `JSON.stringify(req.body)` instead of raw bytes, uses non-constant-time `!==`, lacks timestamp/event-ID replay protection, and crashes or misbehaves if `WEBHOOK_SECRET` is unset.

### Improved Implementation (Node.js / Express)

```javascript
// 1. Explicit allowlist on input & explicit projection on output
app.patch("/api/users/me", requireAuth, async (req, res) => {
  const input = UpdateProfileSchema.parse(req.body); // allows only { displayName, timezone }
  const updated = await db.user.update({
    where: { id: req.user.id },
    data: { displayName: input.displayName, timezone: input.timezone },
    select: { id: true, email: true, displayName: true, timezone: true },
  });
  res.json(updated);
});

// 2. Raw body + constant-time HMAC + timestamp & replay deduplication
app.post("/webhooks/provider", express.raw({ type: "application/json" }), async (req, res) => {
  const secret = process.env.WEBHOOK_SECRET;
  if (!secret) return res.status(500).end();

  const sig = req.get("x-signature") ?? "";
  const timestamp = Number(req.get("x-timestamp"));
  if (!Number.isFinite(timestamp) || Math.abs(Date.now() / 1000 - timestamp) > 300) {
    return res.status(401).end();
  }

  const expected = crypto.createHmac("sha256", secret)
    .update(`${timestamp}.`)
    .update(req.body) // Buffer of exact raw bytes
    .digest();
  const provided = Buffer.from(sig, "hex");
  if (provided.length !== expected.length || !crypto.timingSafeEqual(provided, expected)) {
    return res.status(401).end();
  }

  const event = WebhookEventSchema.parse(JSON.parse(req.body.toString("utf8")));
  await handleEventIdempotently(event);
  return res.status(200).end();
});
```

**How to verify:** Test sending `{ "role": "admin" }` to `PATCH /api/users/me` (ignored/rejected; response excludes sensitive fields), and test webhook rejection on tampered raw body, expired timestamp, invalid hex signature, and duplicate `event.id`.

---

## Common False Positives

- **Flagging `req.body` spread when preceded by a strict schema parser (e.g., Zod `.parse()` without `.passthrough()`):** Zod strips unknown keys by default; in Python/Pydantic, `BaseModel` defaults to `extra='ignore'` (safe only when reading validated model fields—never raw `request.json()`), while `extra='forbid'` rejects unknown keys with `422`. Inspect the schema definition before reporting mass assignment.
- **Demanding webhook signature checks on an app with no inbound webhooks:** Only evaluate webhook security when external webhook endpoints exist.
- **Assuming rate limiting must live inside Node/Python code:** Rate limiting is frequently enforced at API gateways, Cloudflare, Nginx, or AWS WAF; check infrastructure config or record as deployment-dependent.

---

## Related References

- [api-design.md](../architecture/api-design.md) — Contract design, pagination, and error envelopes.
- [authorization.md](./authorization.md) — Object-level and function-level authorization.
- [application-security.md](./application-security.md) — Injection, SSRF, and validation fundamentals.
- [owasp-resources.md](../standards/owasp-resources.md) — OWASP API Security Top 10 (2023) mappings.
