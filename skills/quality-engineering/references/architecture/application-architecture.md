# Application Architecture

## Purpose and Scope

Application architecture defines **how a system is partitioned into components, how dependencies flow between them, and where trust and data boundaries sit**. A quality engineer evaluates architecture by fitness for purpose, clarity of boundaries, and change resilience—never by how closely it resembles trendy enterprise diagrams.

---

## Architectural Styles and Proportionality

| Style | Best Suited For | Common Strengths | Risks When Misapplied |
| :--- | :--- | :--- | :--- |
| **Simple Layered / MVC** | Small-to-medium web apps, CRUD backends, internal tools | Fast onboarding, low ceremony, native framework ergonomics | Business rules trapped in controllers or fat ORM models as domain grows |
| **Modular Monolith** | Growing products with multiple business domains and one/few teams | Strong module boundaries + single deployment + ACID DB transactions | Cross-module table joins bypassing public module interfaces |
| **Hexagonal / Clean Architecture** | Complex business domains needing strict isolation from UI/DB/external SDKs | High domain testability, swappable external adapters | Excessive DTO mapping and boilerplate for simple data-in/data-out apps |
| **Serverless / Event-Driven** | Spiky/event-driven workloads, lightweight integration glue | Low idle cost, isolated handlers | Fragmented control flow, cold-start/timeout surprises, distributed debugging overhead |
| **Microservices** | Large orgs needing independent team deployments or isolated scaling/compliance | Independent release cadence, fault/resource isolation | Distributed monoliths, network latency, partial failure, heavy ops overhead |

**Default bias:** A well-structured **modular monolith** is the right starting point for most web and backend applications until concrete scaling, compliance, or organizational boundaries justify distribution (see [distributed-systems.md](./distributed-systems.md)).

---

## Core Architectural Qualities to Evaluate

### 1. Boundary Integrity and Dependency Direction
- **Presentation/Transport** (HTTP handlers, CLI commands, UI components) should translate inputs/outputs and enforce boundary checks, not embed core business invariants.
- **Domain/Business Logic** should encapsulate rules and invariants without depending directly on HTTP headers, DOM APIs, or raw request streams.
- **Infrastructure/Persistence** should implement data access and third-party integration behind coherent interfaces or module boundaries.

### 2. Trust Boundaries
Every architectural transition between untrusted and trusted zones (browser -> API, public webhook -> worker, external API response -> parser, tenant A -> shared DB) must be explicit and identifiable. Ambiguous boundaries lead to skipped authorization or unvalidated data passing deep into business logic.

### 3. Respecting Existing Architecture
When reviewing a change or feature in an existing codebase:
- Evaluate how well it fits the project's established patterns and framework idioms.
- Prefer minimal, compatible structural improvements (e.g., extracting a domain helper module) over proposing an architectural migration unless the current structure actively blocks correctness, security, or required evolution.

### 4. Composition Root and Configuration Boundaries
Application startup should wire dependencies, database pools, and configuration validation in a predictable entry point rather than letting modules lazily initialize global connections or read unvalidated environment variables at arbitrary times.

---

## How to Investigate Architecture in an Unknown Codebase

1. **Map entry points and modules:** Inspect top-level directory structure, package manifests, router definitions, and startup files (`main`, `app`, `server`, `index`).
2. **Trace one end-to-end request or job:** Follow an incoming request from transport -> validation -> auth -> business logic -> persistence -> response. Note where responsibilities blur.
3. **Check cross-module imports:** Look for circular dependencies, UI/controllers importing database drivers directly (when a service layer already exists), or modules reaching into another module's private tables/internals.
4. **Look for "ceremony without isolation":** Check if layers simply pass identical arguments through 3–4 files (`Router -> Controller -> Service -> Repository`) without adding domain logic, validation, or decoupling.

---

## Practical Example: Over-Abstracted Layers vs. Cohesive Modular Structure

### Flawed Implementation (Gratuitous Pass-Through Layers)

```text
src/
  controllers/userController.ts   # calls userService.getUser(id)
  services/userService.ts         # calls userRepository.findById(id)
  repositories/userRepository.ts  # calls prisma.user.findUnique({ where: { id } })
  mappers/userMapper.ts           # copies 4 fields identically into UserDto
```

**Why it is flawed:** Four files and four abstractions perform a single ORM lookup with zero domain logic, validation, or isolation benefit—every new field requires editing four files in lockstep.

### Flawed Opposite (Business Rules Trapped in Transport)

```typescript
// Express route mixing HTTP parsing, pricing invariants, and raw SQL in one block
app.post("/invoices", async (req, res) => {
  const items = req.body.items; // unvalidated
  let total = 0;
  for (const i of items) total += i.price * i.qty; // trusts client price!
  await db.query(`INSERT INTO invoices (total) VALUES (${total})`);
  res.json({ ok: true });
});
```

**Why it is flawed:** No boundary validation, trusts client-supplied pricing, raw SQL interpolation, and pricing invariants cannot be tested without HTTP/DB infrastructure.

### Context-Appropriate Structure

Keep transport concise (parse/validate request + enforce auth + invoke domain operation + format response) and keep business rules cohesive in domain modules/functions:

```typescript
// Route handler: boundary validation + auth + delegation
app.post("/invoices", requireAuth, async (req, res, next) => {
  try {
    const input = CreateInvoiceSchema.parse(req.body);
    const invoice = await createInvoice(db, req.user.id, input);
    res.status(201).json(invoice);
  } catch (err) {
    next(err);
  }
});
```

**Why it is appropriate:** Clean separation of HTTP concerns from `createInvoice(...)` without empty pass-through classes; `createInvoice` can be unit/integration tested directly and enforces authoritative pricing from server-side catalog records.

---

## Common False Positives

- **Flagging standard framework MVC/MVT structure as "lacking Clean Architecture":** Rails, Django, Laravel, and Next.js apps do not need hexagonal ports-and-adapters unless domain complexity or multi-transport delivery genuinely calls for it.
- **Recommending microservices or message brokers to "improve modularity":** Logical modularity comes from clean internal module boundaries, not network hops.
- **Complaining about missing service layers in simple read-only endpoints:** Directly querying a read model from a clean controller/loader is often simpler and easier to maintain than empty wrapper services.

---

## Related References

- [software-engineering-principles.md](../engineering-foundations/software-engineering-principles.md) — Cohesion, coupling, and modularity foundations.
- [backend-quality.md](./backend-quality.md) — Request lifecycle, validation boundaries, and server-side discipline.
- [distributed-systems.md](./distributed-systems.md) — Evaluating when distribution is justified vs. harmful overengineering.
