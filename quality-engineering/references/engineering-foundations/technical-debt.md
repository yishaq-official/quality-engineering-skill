# Technical Debt

## Purpose and Scope

Technical debt is the **future cost of rework, fragility, and slowed delivery** caused by choosing—intentionally or accidentally—a shortcut or suboptimal structure today instead of a cleaner, sustainable design.

Not every imperfect line of code is high-priority debt. A quality engineer distinguishes **high-interest debt** (actively causing bugs, security gaps, or change bottlenecks) from **benign imperfection** (stable, isolated code that rarely changes).

---

## Categories of Technical Debt

### 1. Structural / Architectural Debt
Cross-cutting tangles: cyclic module dependencies, domain logic trapped in UI/controllers, shared database schemas coupling unrelated services, or lack of clear trust boundaries. **Interest rate:** Very high when the surrounding area changes frequently.

### 2. Implementation & Maintainability Debt
Duplicated business rules that have drifted out of sync, sprawling god functions, brittle global mutable state, or inconsistent error handling. **Interest rate:** High in active modules; low in dormant ones.

### 3. Dependency & Platform Debt
Pinned obsolete runtimes/frameworks, abandoned packages, unapplied security patches, or missing lockfiles. **Interest rate:** Accelerates over time as security fixes stop backporting and upgrade jumps become breaking rewrites.

### 4. Test & Verification Debt
Missing regression tests around critical workflows, flaky E2E suites developers ignore, or tests tightly coupled to internal mocks rather than behavior. **Interest rate:** High—every change becomes risky and slows review velocity.

### 5. Deliberate vs. Accidental Debt
- *Deliberate, documented debt:* A conscious time-boxed shortcut (e.g., single-region CSV export before building async jobs) with clear boundaries so it can be replaced safely.
- *Accidental/reckless debt:* Unchecked copy-pasting, swallowed errors, or bypassed validation caused by lack of understanding or rushed changes without review.

---

## How to Investigate and Prioritize Technical Debt

Never recommend paying down debt just because code looks dated. Evaluate **principal vs. interest**:

1. **Correlate complexity with change frequency:** Inspect surrounding code and, if available, git history (`git log --stat`, hotspot files). Ugly code that hasn't changed in three years and has zero known bugs costs almost zero ongoing interest. Ugly code touched every sprint with recurring regressions costs enormous interest.
2. **Trace failure amplification:** Does the debt hide security risks (e.g., duplicated auth checks where one copy was forgotten), data-corruption risks, or silent failures?
3. **Assess blast radius and test coverage:** Can the module be refactored incrementally behind tests, or does it lack any verification safety net?
4. **Check for "workarounds on top of workarounds":** Multiple patches (`retry twice because cache is stale`, `strip prefix only on Tuesdays`) signal an underlying broken assumption rather than isolated edge cases.

---

## Remediation Strategies

### 1. Leave Low-Interest Debt Alone
If a stable legacy script works reliably, has no security exposure, and is rarely modified, document its boundary rather than triggering a risky rewrite.

### 2. Characterize Before Refactoring
Before modifying fragile undocumented code, write characterization/regression tests capturing current expected behavior so refactoring proves preservation of semantics.

### 3. Incremental Extraction (Strangler / Boy Scout Rule)
Carve out small, well-tested seams around the specific area being modified rather than halting feature work for a "big bang" rewrite. Big-bang rewrites frequently replicate old bugs while introducing new ones.

### 4. Fix Divergent Copies at the Source
When copy-pasted logic has already diverged into subtle inconsistencies (e.g., two permission or pricing functions returning slightly different answers), establish which behavior is authoritative before consolidating.

---

## Practical Example: High-Interest vs. Low-Interest Debt Triage

### Scenario
During an assessment of a backend service, two issues are observed:
1. `src/reports/legacy_csv_v1.py`: 250-line procedural script from 3 years ago; untouched since creation; generates an internal monthly archive; no user input; outputs deterministic files.
2. `src/billing/calculate_invoice.py` and `src/checkout/preview_order.py`: Two nearly identical tax-and-discount calculation blocks. Three recent bug reports involved checkout totals mismatching final invoice totals.

### Reasoning and Prioritization

- **Issue 1 (`legacy_csv_v1.py`) — Low Priority / Informational:** Imperfect structure, but isolated, deterministic, rarely modified, and low risk. Recommend leaving untouched unless requirements change.
- **Issue 2 (Divergent billing math) — High Priority:** Active high-interest debt causing real financial discrepancies and recurring regressions.

### Recommended Remediation for Issue 2

1. Write characterization tests capturing authoritative tax/discount rules across edge cases (rounding, zero-tax items, stacked coupons).
2. Extract a single pure domain function `calculate_order_totals(...)` used by both checkout preview and invoice generation.
3. Verify parity between preview and invoice outputs across test scenarios before removing the duplicate blocks.

---

## Common False Positives

- **Treating unfamiliar or older-style code as urgent technical debt:** Code written before newer syntax features (e.g., callbacks or class components in maintained code) is not automatically defective if it is clear, tested, and reliable.
- **Recommending a full rewrite without evidence:** Rewrites carry high regression risk and rarely justify the cost unless existing architecture fundamentally prevents required correctness, security, or scale.
- **Listing style nitpicks as technical debt:** Formatting, import order, or minor naming preferences are trivial unless they actively obscure intent or cause bugs.

---

## Related References

- [software-engineering-principles.md](./software-engineering-principles.md) — Evaluating coupling and DRY trade-offs before consolidating code.
- [clean-code-and-maintainability.md](./clean-code-and-maintainability.md) — Assessing local readability and safe refactoring.
- [application-architecture.md](../architecture/application-architecture.md) — Addressing structural debt at system boundaries.
