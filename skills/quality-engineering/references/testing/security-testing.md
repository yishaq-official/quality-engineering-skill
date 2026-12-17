# Security Testing

## Purpose and Scope

Security testing verifies that **authentication, authorization, input validation, cryptographic boundaries, and abuse protections actually hold under adversarial inputs**—not just that happy-path users can log in and use features.

**Safety boundary:** Automated and manual security tests during development/review should target local/test environments using non-destructive test suites. Never run destructive, noisy, or disruptive security tests against production or unauthorized external targets.

---

## High-Value Security Test Categories

### 1. Authorization and Tenant-Isolation Tests (Highest ROI)
Many critical security vulnerabilities (IDOR / BOLA, BFLA, cross-tenant leakage) pass every functional test because functional suites only test an authorized user accessing their *own* resource.

Always verify negative authorization tests exist for:
- **Cross-user access (BOLA/IDOR):** User A creates a resource -> User B attempts `GET`, `PATCH`, `DELETE`, export, or sub-action on User A's ID -> assert `403` or `404` and verify resource state is unchanged.
- **Cross-tenant isolation (including warm caches):** User in Org B attempts to query, filter (`?orgId=orgA`), update, or reference an entity belonging to Org A. When caching exists, also test **warm-cache isolation** (Org A fetches `/api/reports/:id` to populate cache, then Org B requests the same ID and must still receive `403`/`404`).
- **Privilege boundaries (BFLA):** Unauthenticated caller (`401`) and standard role (`403`) attempting admin/staff endpoints.
- **Property-level protection (BOPLA / Mass Assignment):** Submitting `{ "role": "admin", "isVerified": true, "balance": 99999 }` in registration/profile-update requests does not elevate privileges or mutate protected fields.

### 2. Authentication and Session/Token Tests
- Reject missing, expired, malformed, and wrong-signature/wrong-audience tokens (`401`).
- Reject `alg: "none"` or algorithm-confused tokens where applicable.
- Verify sessions/refresh tokens are **actually invalidated** on logout and password reset (replaying the old cookie/refresh token fails).
- Verify login/reset rate limiting activates (when implemented in app code) and login errors do not reveal whether an email exists.

### 3. Input, Injection, and Boundary Abuse Tests
- **SQL / NoSQL injection payloads:** Test special characters (`' OR 1=1 --`) and MongoDB operator objects (`{"$ne": ""}`) in search, filter, sort, and login fields—asserting safe handling (`400`/`422` or literal non-matching search, never `500` syntax error or unauthorized records).
- **Path traversal & upload checks:** Test `../../etc/passwd` and disallowed file types/oversized uploads.
- **XSS / URL checks:** Verify script payloads (`<script>alert(1)</script>`) or `javascript:` URLs are escaped, sanitized, or rejected rather than rendered executable.
- **Webhook & replay checks:** Tampered raw body, mismatched HMAC signature, stale timestamp, and duplicate event replay.

### 4. Static & Dependency Security Verification
Complement functional security tests with non-destructive automated checks when permitted:
- Dependency vulnerability audits (`npm audit`, `pip-audit`, `govulncheck`, `cargo audit`).
- Secret scanning in CI and linters/SAST rules tuned to minimize false positives.

---

## How to Investigate Security Test Coverage

1. **Inspect auth and multi-tenant test files:** Look specifically for multi-user fixtures (`userA`, `userB`, `admin`, `otherTenant`)—if every test uses a single seeded `testUser`, cross-user and cross-tenant isolation are likely untested!
2. **Check negative assertions on sensitive endpoints:** Inspect tests for password reset, file download, webhooks, role changes, and profile updates to see whether abuse cases are asserted.
3. **Check whether tests actually exercise security middleware:** Beware of test harnesses that bypass auth middleware globally (`mockAuthMiddleware` returning `admin` for every test) without separately testing the real auth path.

---

## Practical Example: Cross-Tenant Isolation & Mass Assignment Security Test

### Flawed Security Coverage
```python
def test_update_profile_and_get_project(client, user_a_headers, project_a):
    assert client.patch("/api/me", json={"name": "Alice"}, headers=user_a_headers).status_code == 200
    assert client.get(f"/api/projects/{project_a.id}", headers=user_a_headers).status_code == 200
```
*Only tests authorized happy paths—completely blind to BOLA and privilege escalation.*

### Improved Security Test Suite (Pytest / FastAPI-style)

```python
def test_cannot_escalate_role_via_profile_update(client, db, user_a, user_a_headers):
    res = client.patch(
        "/api/me",
        json={"name": "Alice", "role": "admin", "organization_id": 999},
        headers=user_a_headers,
    )
    assert res.status_code in (200, 422)
    db.refresh(user_a)
    assert user_a.role == "member"
    assert user_a.organization_id != 999

def test_cross_tenant_project_access_is_denied(client, user_b_headers, org_a_project):
    res = client.get(f"/api/projects/{org_a_project.id}", headers=user_b_headers)
    assert res.status_code in (403, 404)

    del_res = client.delete(f"/api/projects/{org_a_project.id}", headers=user_b_headers)
    assert del_res.status_code in (403, 404)
```

**Why it is appropriate:** Proves server-side state invariance against mass assignment (`db.refresh(user_a)`) and verifies both read and destructive cross-tenant isolation across distinct tenant identities.

---

## Common False Positives

- **Demanding penetration-test fuzzing suites inside small unit-test repos:** Targeted negative authorization, validation, and boundary tests inside existing integration suites provide far better value than heavyweight fuzzers for standard web apps.
- **Flagging a test file for mocking auth in *non-auth* unit tests:** Using an authenticated test helper for functional feature tests is normal, *provided* separate integration tests verify the real auth and authorization enforcement path end-to-end.

---

## Related References

- [authorization.md](../security/authorization.md) — BOLA/BFLA/BOPLA and tenant isolation principles.
- [authentication.md](../security/authentication.md) — Session, token, and password security behaviors to verify.
- [api-security.md](../security/api-security.md) — Webhook, mass assignment, and rate-limit behaviors to test.
- [unit-and-integration-testing.md](./unit-and-integration-testing.md) — Writing real boundary integration tests.
