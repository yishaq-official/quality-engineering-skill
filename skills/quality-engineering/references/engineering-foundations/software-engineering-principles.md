# Software Engineering Principles

## Purpose and Scope

Foundational software engineering principles exist to keep software **changeable, understandable, and reliable** over its intended lifetime. A Senior Software Quality Engineer does not treat these principles as aesthetic laws; instead, they use them to predict where a codebase will resist change, hide defects, or collapse under accidental complexity.

---

## Core Principles and Their Trade-offs

### 1. Separation of Concerns (SoC) and Modularity

**Mechanism:** Each module or layer owns a distinct responsibility (e.g., transport parsing, business rules, persistence) and communicates through narrow, explicit interfaces.

**Why it matters:** When transport details, business rules, and SQL live in a single handler, changing any one concern risks breaking the others, and testing business logic requires booting HTTP servers and databases.

**When separation backfires:** Splitting a 30-line script or simple CRUD endpoint across five pass-through layers (`Controller -> Facade -> Service -> Manager -> Repository`) adds navigation overhead and boilerplate without isolating any real complexity.

### 2. Cohesion and Coupling

- **Cohesion:** How tightly the elements inside a single module belong together. High cohesion means a module changes for one cohesive domain reason.
- **Coupling:** How much one module depends on the internal details of another.
  - *Afferent coupling (fan-in):* How many modules depend on this component (high fan-in makes changes risky and demands stable interfaces).
  - *Efferent coupling (fan-out):* How many modules this component depends on (high fan-out makes testing and reasoning brittle).
  - *Temporal/hidden coupling:* Callers must invoke methods in an undocumented order or mutate shared global state.

**Investigation tactic:** Inspect import graphs and constructor parameters. If changing a database column forces edits across controllers, serializers, and UI components, coupling is leaking across boundaries.

### 3. Encapsulation and Abstraction Boundaries

**Mechanism:** Hide *volatile implementation details* behind stable contracts that expose *what* a component does, not *how* it stores state or talks to infrastructure.

**Evaluation rule:** A good abstraction reduces the cognitive load required to use it correctly and makes invalid states hard to represent. A leaky abstraction forces callers to understand internal flags, call order, or storage quirks just to avoid bugs.

### 4. DRY vs. Premature Deduplication

**Mechanism:** *Don't Repeat Yourself* targets **duplication of authoritative business knowledge and rules**, not accidental similarity of code structure.

**Common failure mode (The Wrong Abstraction):** Merging two endpoints or workflows into one parameterized helper simply because they look structurally alike today. As their business rules diverge, the shared helper accumulates boolean flags (`isAdminFlow`, `skipValidation`, `legacyMode`) until every change breaks unrelated callers.

**Rule of thumb:** Duplication across two places with independent lifecycles is cheaper than the wrong shared abstraction. Extract shared logic when the duplicated pieces represent the *same* underlying concept and will genuinely evolve together.

### 5. KISS and YAGNI

- **KISS (Keep It Simple, Stupid):** Prefer direct, readable control flow and minimal moving parts over clever meta-programming or speculative indirection.
- **YAGNI (You Aren't Gonna Need It):** Do not build plugin systems, multi-provider abstractions, generic event buses, or configuration engines for hypothetical future requirements that have no concrete evidence today.

**Proportionality check:** Ask what concrete change is *actually expected* in the next iteration. Building an interface for a second payment gateway makes sense if multi-gateway routing is on the near-term roadmap; building it "just in case" for an internal tool creates dead weight.

### 6. Dependency Direction

Depend on stable concepts rather than volatile details. Domain/business logic should not import HTTP request objects, CLI argument parsers, or UI framework primitives directly; instead, edge adapters translate external inputs into domain types.

---

## How to Investigate Principles in Existing Code

1. **Identify project scale and lifecycle:** Check repository size, commit history/structure, team conventions, and whether the project is a CLI utility, prototype, monolith, or multi-service platform.
2. **Trace a realistic change:** Pick a recent feature or likely modification (e.g., "add a new notification channel" or "change discount rules"). Count how many unrelated files must be edited and whether hidden assumptions break.
3. **Inspect boundary crossings:** Check whether domain functions take raw HTTP `req`/`res` objects, reach into global singletons, or return raw database driver rows directly to callers.
4. **Look for flag proliferation:** Boolean flags passed through multiple call layers (`dryRun`, `skipAuth`, `fromCron`) often indicate merged concerns that should be separate, explicit entrypoints.

---

## Practical Example: Premature DRY vs. Cohesive Separation

### Flawed Implementation (Flag-Driven Shared Helper)

```typescript
// Two distinct business workflows forced into one helper
async function processOrder(order: Order, isExpress: boolean, skipInventory: boolean, notifyWebhook: boolean) {
  if (!skipInventory) {
    await reserveStock(order.items);
  }
  const fee = isExpress ? calculateExpressFee(order) : calculateStandardFee(order);
  await saveOrder(order, fee);
  if (notifyWebhook) {
    await sendPartnerWebhook(order);
  }
}
```

**Why it is flawed:** Standard checkout, internal manual backfill (`skipInventory=true`), and partner fulfillment (`notifyWebhook=true`) have different invariants and failure modes. Adding a fourth flag risks breaking existing callers and hides which combinations are valid.

**How to investigate:** Search all call sites of `processOrder`. When callers pass different constant booleans at every call site, the callers are actually invoking distinct operations disguised as one function.

### Improved Implementation (Explicit Entrypoints + Shared Core Step)

```typescript
async function placeCustomerOrder(order: CustomerOrder, shippingTier: "standard" | "express") {
  await reserveStock(order.items);
  const fee = shippingTier === "express" ? calculateExpressFee(order) : calculateStandardFee(order);
  return saveOrder(order, fee);
}

async function importBackfillOrder(order: HistoricalOrder) {
  // Explicitly bypasses stock reservation because historical orders are already fulfilled
  return saveOrder(order, order.recordedFee);
}
```

**Why it is appropriate:** Each entrypoint makes its invariants explicit, shares `saveOrder` without coupling unrelated workflows through boolean flags, and removes impossible state combinations.

**How to verify:** Confirm each entrypoint has focused tests verifying its own invariants (e.g., `placeCustomerOrder` reserves stock; `importBackfillOrder` does not) and no call sites pass ambiguous boolean flags.

---

## Common False Positives

- **Flagging two similar 5-line data-mapping blocks as a DRY violation:** Minor structural similarity across separate domain features (e.g., User DTO vs. Vendor DTO) is often healthy decoupling.
- **Demanding layered interfaces in small scripts or simple apps:** A straightforward 200-line service with direct database queries in route handlers may be clearer and easier to maintain than forced hexagonal layers, provided inputs are validated and queries are parameterized.
- **Complaining about coupling to the core web framework:** Using framework primitives (e.g., Django ORM, Rails ActiveRecord, FastAPI dependencies) idiomatically in an application built on that framework is normal—not a violation unless business invariants become untestable or tangled with HTTP transport quirks.

---

## Related References

- [clean-code-and-maintainability.md](./clean-code-and-maintainability.md) — Module-level clarity, control flow, and safe refactoring.
- [solid-and-design-patterns.md](./solid-and-design-patterns.md) — Evaluating SOLID and design patterns without abstraction bloat.
- [technical-debt.md](./technical-debt.md) — Prioritizing structural weaknesses by actual change cost and risk.
- [application-architecture.md](../architecture/application-architecture.md) — System-wide boundaries and architectural proportionality.
