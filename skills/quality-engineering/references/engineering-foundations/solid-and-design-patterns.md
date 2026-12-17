# SOLID and Design Patterns

## Purpose and Scope

SOLID principles and design patterns are **tools for managing change and isolating complexity**, not mandatory architectural badges. Enforced mechanically, they create over-abstracted, fragmented codebases that are harder to navigate and debug than the problems they were meant to solve.

A quality engineer evaluates whether a principle or pattern solves a **demonstrated problem** in the codebase—and flags both missing boundaries that cause pain and gratuitous abstractions that add friction.

---

## Pragmatic Evaluation of SOLID

### Single Responsibility Principle (SRP)

- **Meaning:** A module or class should have one cohesive reason to change (one actor or domain responsibility), *not* "only one method."
- **Real failure mode:** A `UserService` that handles password hashing, Stripe billing webhooks, PDF invoice rendering, and SMTP email formatting—changing email templates risks breaking billing.
- **Over-application trap:** Splitting a cohesive `Order` module into `OrderValidator`, `OrderCalculator`, `OrderMapper`, and `OrderSaver` when they always change together and share tight internal state.

### Open/Closed Principle (OCP)

- **Meaning:** Be able to introduce new variants (e.g., a new export format or notification channel) without editing fragile core dispatch logic everywhere.
- **Over-application trap:** Designing plugin registries, reflection loaders, and abstract factories when only two fixed variants exist and no third is planned. A simple `switch` or lookup map is easier to read and refactor later.

### Liskov Substitution Principle (LSP)

- **Meaning:** Subtypes or interface implementations must honor the behavioral contract (preconditions, postconditions, error behavior, side effects) expected by callers.
- **Real failure mode:** A `ReadOnlyStorage` implementing a `Storage` interface and throwing `UnsupportedOperationException` on `save()`, or a subclass silently changing unit semantics (seconds vs. milliseconds).

### Interface Segregation Principle (ISP)

- **Meaning:** Callers should not be forced to depend on (or mock in tests) methods they do not use.
- **Real failure mode:** A 15-method `AuthProvider` interface forcing a simple health-check consumer or unit test to stub 14 unrelated methods.

### Dependency Inversion Principle (DIP)

- **Meaning:** High-level business policy should not be tightly wired to low-level infrastructure implementations (e.g., raw SMTP client or specific cloud SDK) when decoupling enables testing or swappability.
- **Over-application trap:** Creating a 1:1 `IFooRepository` / `FooRepositoryImpl` pair for every class in languages or frameworks where testing against an in-memory/test DB or simple function injection works cleanly without extra boilerplate.

---

## Evaluating Design Patterns by the Problem They Solve

Never recommend a design pattern without stating the concrete problem it addresses and why a simpler construct is insufficient:

| Pattern | Problem It Actually Solves | Simpler Alternative Often Enough |
| :--- | :--- | :--- |
| **Strategy** | Multiple interchangeable algorithms selected at runtime with complex per-variant logic | Function parameter/callback or small lookup table (`Record<Type, Handler>`) |
| **Factory** | Complex conditional object construction with shared validation/wiring | Plain constructor, helper function, or static `from...()` factory method |
| **Adapter** | Translating an incompatible external SDK/legacy API into your domain contract | Thin wrapper module/function around the external client |
| **Decorator** | Composing cross-cutting behavior (caching, metrics, retries) dynamically around a contract | Direct wrapper function or framework middleware |
| **Repository** | Isolating complex persistence queries from rich domain logic across multiple aggregates | Direct query module or framework ORM models in simple CRUD apps |

**Language awareness:** Classical GoF patterns were shaped by static, class-heavy OOP (C++, Java 1.4). In TypeScript, Python, Go, or modern Java/C#, first-class functions, structural typing/interfaces, closures, and middleware pipelines often solve the same problem with far less ceremony.

---

## How to Investigate Abstractions and Patterns

1. **Count implementations per interface:** If an interface has only one production implementation and exists purely "for architecture," ask whether it improves testability or just doubles navigation hops (`Go to Definition` landing on an interface instead of behavior).
2. **Trace how a new variant gets added:** If adding a new provider or rule requires editing five separate `if/else` chains across different files, a map/strategy boundary is genuinely missing.
3. **Check contract consistency across implementations:** Verify whether all implementations of an interface handle errors, nulls, timeouts, and transactions consistently (LSP).
4. **Assess test friction:** If testing a 20-line business rule requires mocking six repository and service interfaces, boundaries are poorly drawn.

---

## Practical Example: Unnecessary Pattern Ceremony vs. Pragmatic Dispatch

### Flawed Implementation (Over-engineered JavaScript/TypeScript)

```typescript
interface DiscountStrategy {
  apply(amount: number): number;
}
class NoDiscountStrategy implements DiscountStrategy { apply(a: number) { return a; } }
class Percent10Strategy implements DiscountStrategy { apply(a: number) { return a * 0.9; } }
class DiscountStrategyFactory {
  create(code: string): DiscountStrategy {
    if (code === "SAVE10") return new Percent10Strategy();
    return new NoDiscountStrategy();
  }
}
```

**Why it is flawed:** Five types and indirection layers to perform a trivial lookup, while silently ignoring unrecognized codes (`return new NoDiscountStrategy()`) and hiding simple arithmetic behind class boilerplate.

### Context-Appropriate Alternative (Data-Driven Lookup)

```typescript
const DISCOUNT_RATES: Record<string, number> = {
  SAVE10: 0.1,
  SAVE20: 0.2,
};

export function applyDiscount(amountCents: number, code?: string): number {
  if (!code) return amountCents;
  const rate = DISCOUNT_RATES[code];
  if (rate === undefined) {
    throw new InvalidDiscountCodeError(code);
  }
  return Math.round(amountCents * (1 - rate));
}
```

**Why it is appropriate:** Adding a static percentage tier is a one-line data change (OCP without boilerplate), invalid codes fail explicitly, and integer cents avoid floating-point drift. If future tiers later require complex eligibility rules (e.g., buy-X-get-Y, user-tier predicates), *then* evolving the map values to strategy functions `(ctx) => number` is trivial and justified.

**How to verify:** Unit-test valid codes, missing code, unknown code rejection, and rounding edge cases.

---

## Common False Positives

- **Flagging a direct `switch` or `if/else` with 2–3 clear branches as an OCP violation:** Explicit branching is easy to read and verify until complexity or external extension points actually demand polymorphism.
- **Demanding Repository abstractions over an ORM in a small CRUD service:** Wrapping Prisma, Django ORM, or SQLAlchemy in thin pass-through repositories (`findById`, `save`) often hides useful ORM capabilities (transactions, eager loading) while adding boilerplate.
- **Criticizing Go or functional codebases for lacking OOP class hierarchies:** Evaluate cohesion, interface contracts, and testability according to the language's idioms.

---

## Related References

- [software-engineering-principles.md](./software-engineering-principles.md) — Underlying modularity, coupling, and YAGNI principles.
- [clean-code-and-maintainability.md](./clean-code-and-maintainability.md) — Readability and cognitive load considerations.
- [application-architecture.md](../architecture/application-architecture.md) — Structural patterns at the application level.
