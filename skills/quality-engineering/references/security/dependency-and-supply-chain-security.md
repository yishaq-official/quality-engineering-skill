# Dependency and Supply Chain Security

## Purpose and Scope

Modern applications rely heavily on open-source packages, transitive dependencies, container base images, and CI/CD pipelines. **Software Supply Chain Failures (`A03:2025`)** occur when vulnerable, abandoned, compromised, or unpinned dependencies undermine an otherwise well-written codebase.

A quality engineer evaluates dependency risk pragmatically: auditing known vulnerabilities and lockfile hygiene, reducing unnecessary dependencies, and **avoiding blind mass upgrades** that introduce breaking regressions.

---

## Core Supply Chain Risk Areas

### 1. Known Vulnerable Versions and Transitive Dependencies
- Direct dependencies pull in dozens or hundreds of transitive packages. A vulnerability in a transitive parser, image processor, or auth library can expose the application if the vulnerable code path is reachable.
- **Reachability matters:** Not every CVE in a dev-only build tool or unused optional dependency is exploitable at runtime. Assess whether the package is runtime vs. dev-only and whether the vulnerable function/input path is actually invoked.

### 2. Lockfiles and Build Reproducibility
- Applications (as opposed to reusable libraries) should commit lockfiles (`package-lock.json`, `pnpm-lock.yaml`, `poetry.lock`, `uv.lock`, `go.sum`, `Cargo.lock`) and install deterministically in CI (`npm ci`, `pip install --require-hashes` or locked sync) so builds do not silently pull unreviewed newer releases.
- Missing lockfiles or loose ranges (`*`, `latest`) expose builds to sudden breaking changes and supply-chain hijacking.

### 3. Unnecessary Dependencies and Package Provenance
- **Attack surface reduction:** Installing large or unmaintained packages for trivial 5-line utilities increases transitive exposure, bundle size, and maintenance burden.
- Check maintenance health (active security response, clear provenance/repository link) and watch for typosquatting or suspicious install scripts (`postinstall`).

### 4. Automated Audits, SBOMs, and Build Integrity
- Use native ecosystem audit tools when available and permitted: `npm audit` / `pnpm audit`, `pip-audit`, `govulncheck`, `cargo audit`, `bundle audit`, or SCA scanners (Trivy, Grype, OSV-Scanner).
- Generate a **Software Bill of Materials (SBOM)** (CycloneDX / SPDX) when compliance or operational inventory requires tracking shipped components.
- Protect CI/CD build integrity: pin GitHub Actions / CI plugins to immutable commit SHAs (or trusted verified tags), restrict workflow token permissions (`permissions: read-all` / least privilege), and avoid executing untrusted PR code with write/secret privileges.

---

## Safe Remediation Discipline

**Never recommend running `npm audit fix --force` or blindly bumping every major dependency.**

1. Verify whether the advisory affects a reachable runtime path or only build/test tooling.
2. Prefer targeted minor/patch updates or lockfile resolution overrides that stay within compatible semver ranges.
3. Review changelogs/breaking changes for major bumps and run the test suite (and build) after updating.
4. Where no patch exists yet, assess compensating mitigations (disabling vulnerable feature, input filtering, replacing the package).

---

## How to Investigate Dependency & Supply Chain Posture

1. **Inspect manifests and lockfiles:** Check `package.json` + lockfile, `pyproject.toml`/`requirements.txt`, `go.mod`/`go.sum`, `Dockerfile`, and `.github/workflows/*.yml`.
2. **Run available non-destructive audit tools** (when permitted) and interpret results by runtime reachability, severity, and exploitability rather than raw alert count.
3. **Check dependency necessity:** Look for redundant libraries doing identical jobs (e.g., three HTTP clients or two validation libraries) or heavy packages used for trivial functions.
4. **Inspect CI workflows:** Check for unpinned third-party actions, `pull_request_target` checkout hazards, or overly broad `GITHUB_TOKEN` permissions.

---

## Practical Example: Unpinned Dependencies & Unreachable vs. Reachable CVE Triage

### Scenario
An audit of a Node.js web service finds:
1. No `package-lock.json` committed; `Dockerfile` runs `npm install` (pulls mutable versions on every build).
2. `npm audit` reports:
   - **Advisory A (High):** Prototype pollution / ReDoS in a transitive `build-css-minifier` package used only by an offline dev build script.
   - **Advisory B (Critical):** Path traversal / auth bypass in the runtime HTTP/JWT dependency used on every API request.

### Reasoning and Recommendation
- **Lockfile / CI build:** High priority—commit `package-lock.json` and switch `Dockerfile` / CI to `npm ci` for deterministic builds.
- **Advisory B (Runtime):** High/Critical priority—directly reachable on untrusted network requests; upgrade to the patched version and run full auth integration tests.
- **Advisory A (Dev/build-only):** Low immediate runtime risk—schedule normal dev-dependency update without blocking an urgent release or blindly forcing major upgrades.

---

## Common False Positives

- **Treating every `npm audit` moderate/high dev-dependency alert as a production blocker:** ReDoS in a local test runner or CLI linter rarely affects production runtime availability unless untrusted users supply inputs to it.
- **Flagging `package-lock.json` absence in a reusable library repo intentionally distributed on npm/PyPI:** Libraries don't force transitive lockfiles onto downstream consumers (though CI testing with a lockfile is still helpful); applications *do* need committed lockfiles.
- **Demanding SBOMs and SLSA provenance tooling for small internal scripts:** Match supply-chain rigor to project criticality.

---

## Related References

- [security-foundations.md](./security-foundations.md) — Attack surface reduction and least privilege.
- [secure-configuration.md](./secure-configuration.md) — Build/runtime configuration hygiene.
- [nist-resources.md](../standards/nist-resources.md) — NIST SSDF (`SP 800-218`) supply-chain practices.
- [owasp-resources.md](../standards/owasp-resources.md) — OWASP Top 10:2025 `A03:2025 – Software Supply Chain Failures`.
