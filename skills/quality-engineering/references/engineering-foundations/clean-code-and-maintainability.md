# Clean Code and Maintainability

## Purpose and Scope

Maintainable code allows engineers to **understand behavior quickly, modify logic safely, and diagnose failures accurately**. Clean code is evaluated by cognitive load and defect resistance—not line counts, rigid formatting dogma, or syntactic cleverness.

---

## Key Dimensions of Code-Level Quality

### 1. Naming and Domain Vocabulary

- Names should express **intent, units, and domain meaning** (`retryDelayMs`, `unverifiedEmailUsers`, `maxPayloadBytes`) rather than implementation mechanics (`dataList`, `temp2`, `flag`).
- Boolean names should answer a clear yes/no question (`isActive`, `hasPermission`, `canRetry`) and avoid double negatives (`!isNotDisabled`).
- Consistency matters more than personal preference: match the codebase's existing domain terminology rather than introducing synonyms (`client` vs. `customer` vs. `account`) for the same concept.

### 2. Function Design and Cognitive Load

Evaluate functions by how easy it is to hold their state and branches in working memory:

- **Shallow nesting and early returns:** Validate preconditions and handle failure/edge cases early so the primary execution path stays unindented and obvious.
- **Visible side effects:** Functions named `get...`, `calculate...`, or `validate...` should not silently mutate databases, global caches, or passed-in objects.
- **Explicit inputs and outputs:** Prefer passing needed dependencies or values explicitly over reading implicit module globals or mutating shared arguments.

**Caution against mechanical splitting:** Extracting every 5-line block into a single-use helper (`validateStepOne`, `processPartA`) scatters sequential logic across files and *increases* cognitive load. Extract a helper when it encapsulates a coherent sub-concept, removes meaningful duplication, or isolates a testable branch.

### 3. Control Flow and State Discipline

- Keep state transitions explicit and localized; prefer immutable values or constrained state machines over flags mutated across distant branches.
- Avoid hidden temporal dependencies (e.g., calling `init()` before `run()` where forgetting throws an obscure `NullPointerException` or `AttributeError` later).
- Prefer explicit exhaustive handling (e.g., `switch`/pattern matching over known enums/unions with explicit error handling on unexpected variants) over silent `else` fallbacks that mask new states.

### 4. Comments and Documentation

- **Code explains *what* and *how*; comments explain *why*.**
- Valuable comments record invariants, non-obvious ordering constraints, external API quirks, regulatory/business rules, or why a simpler approach was rejected.
- Redundant comments (`// increment counter by 1`) and commented-out dead code add noise and rot quickly.

### 5. Module-Level Error, Logging, and Configuration Hygiene

- Do not swallow exceptions silently (`except Exception: pass` or empty `catch {}`)—this turns localized failures into mysterious downstream data corruption.
- Distinguish expected domain errors (invalid input, missing record) from unexpected system faults (DB connection lost) so callers can react appropriately.
- Keep environment/configuration lookup centralized at startup or config boundaries rather than scattering `process.env.X` / `os.getenv()` calls with inconsistent defaults across business logic.

---

## How to Investigate Maintainability in Existing Code

1. **Read as a maintainer encountering a bug:** Pick a critical workflow (e.g., billing calculation, webhook processing, permission check). Can you trace inputs, state changes, and failure behavior without jumping through excessive indirection or guessing hidden mutations?
2. **Check failure paths, not just happy paths:** Many real defects hide in `catch` blocks, partial cleanup, `null`/`None`/`undefined` propagation, or stale fallback defaults.
3. **Look for "shotgun surgery" and fragile conditionals:** Deeply nested `if/else` trees checking overlapping flags or string literals often hide uncovered combinations.
4. **Check testability before recommending refactors:** Never advise rewriting hard-to-read working code unless behavior is covered by tests or a clear, concrete defect/change risk justifies the refactor.

---

## Practical Example: Deep Nesting and Silent Failure vs. Clear Control Flow

### Flawed Implementation (Python)

```python
def apply_discount(order, coupon_code, user):
    discount = 0
    if order is not None:
        if coupon_code:
            coupon = get_coupon(coupon_code)
            if coupon:
                if not coupon.expired:
                    if user.tier == "vip" or not coupon.vip_only:
                        discount = order.total * (coupon.percent / 100)
                        order.total = order.total - discount
    return discount
```

**Why it is flawed:**
1. Deep nesting obscures the conditions under which a discount applies.
2. Mutates `order.total` as a hidden side effect while returning `discount`.
3. Silently returns `0` for invalid, expired, or ineligible coupons—callers cannot distinguish "no coupon supplied" from "expired coupon rejected."

**How to investigate:** Trace callers of `apply_discount` to see whether the UI or API expects validation feedback on expired/ineligible coupons and whether `order.total` is later recalculated or persisted directly.

### Improved Implementation (Python)

```python
def calculate_discount(order_total: int, coupon: Coupon | None, is_vip: bool) -> int:
    """Return discount amount in minor currency units without mutating order state."""
    if coupon is None:
        return 0
    if coupon.is_expired():
        raise CouponError("Coupon has expired")
    if coupon.vip_only and not is_vip:
        raise CouponError("Coupon requires VIP membership")

    return (order_total * coupon.percent) // 100
```

**Why it is appropriate:**
- Guard clauses keep the happy path flat and readable.
- Pure calculation eliminates hidden mutation and makes unit testing trivial (no full `Order` or `User` ORM mocks required).
- Explicit domain errors prevent silent failure while keeping monetary math in integer minor units (avoiding float rounding drift).

**How to verify:** Add unit tests covering `None` coupon, expired coupon, non-VIP user on VIP-only coupon, valid discount rounding, and confirm callers handle `CouponError` explicitly.

---

## Common False Positives

- **Enforcing arbitrary line-count rules:** A cohesive 45-line parser or SQL query builder with clear sections is often cleaner than five artificial 9-line fragments.
- **Flagging idiomatic language features as unreadable:** List comprehensions in Python, `err != nil` early returns in Go, or standard `map`/`filter` pipelines in TypeScript are readable to practitioners of those languages unless heavily nested.
- **Recommending stylistic rewrites in untouched code:** Do not ask developers to rename variables or reformat working, out-of-scope modules during a targeted feature review.

---

## Related References

- [software-engineering-principles.md](./software-engineering-principles.md) — Core modularity, cohesion, coupling, and DRY trade-offs.
- [solid-and-design-patterns.md](./solid-and-design-patterns.md) — When abstractions and patterns help versus hurt readability.
- [technical-debt.md](./technical-debt.md) — Deciding when cleanup is worthwhile versus risky churn.
