# Example: False-Positive Investigation and Elimination

This example shows how investigating surrounding code, middleware, and framework defaults prevents false-positive findings that waste developer time and erode trust.

---

## Case 1: Suspected SQL Injection in Tagged Template

### Initial Suspicion
A quick scan spots raw SQL inside `src/repositories/reports.ts`:

```typescript
export async function getMonthlyTotals(sql: SqlClient, orgId: string, minCents: number) {
  return sql`
    SELECT month, SUM(amount_cents) AS total
    FROM invoices
    WHERE organization_id = ${orgId} AND amount_cents >= ${minCents}
    GROUP BY month
  `;
}
```

### Investigation (Don't Flag on Keyword Alone!)
1. Inspect imports in `src/repositories/reports.ts`: `sql` is imported from `postgres` (`postgres.js`) / `Prisma.sql`.
2. Verify driver semantics: JavaScript **tagged template functions** (`sql\`...\``) receive static string chunks separately from interpolated expression arguments and compile them to bound `$1, $2` parameters—unlike plain template string interpolation passed into `db.query(\`...\`)`.

### Decision
**False Positive — Do Not Report as SQL Injection.** Confirm that no `sql.unsafe(...)` or string concatenation (`"SELECT ... " + var`) exists nearby, and move on.

---

## Case 2: Suspected Missing CSRF Protection on REST API

### Initial Suspicion
Reviewing a React SPA + Go API (`cmd/api/main.go`), no CSRF middleware or `X-CSRF-Token` validation exists anywhere in the Go router.

### Investigation
1. Trace authentication in `internal/middleware/auth.go` and `web/src/lib/api.ts`.
2. Observe that the Go API **never** sets, reads, or falls back to authentication cookies anywhere in `auth.go`—it accepts strictly `Authorization: Bearer <token>` from HTTP headers, and CORS is configured to exact origin `https://app.example.com`.
3. Cross-origin websites cannot trigger browsers to attach a custom `Authorization` header silently via `<form>` or `<img>` without CORS preflight approval.

### Decision
**False Positive — Do Not Flag Missing CSRF Tokens.** *(Separate concern: inspect `web/src/lib/api.ts` for where the Bearer token is stored—if in `localStorage`/`sessionStorage`, evaluate XSS exposure and token lifetime under `frontend-quality.md` and `authentication.md` rather than misdiagnosing it as CSRF.)*

---

## Case 3: Suspected XSS in `dangerouslySetInnerHTML`

### Initial Suspicion
Found `<div dangerouslySetInnerHTML={{ __html: renderedBio }} />` in `components/ProfileBio.tsx`.

### Investigation
1. Trace `renderedBio` backwards to lines 8–14 of `ProfileBio.tsx`:
   ```tsx
   import DOMPurify from "dompurify";
   const rawHtml = markdownToHtml(user.bio);
   const renderedBio = DOMPurify.sanitize(rawHtml, { USE_PROFILES: { html: true } });
   ```
2. Verify `user.bio` cannot bypass `DOMPurify.sanitize` before reaching `dangerouslySetInnerHTML`, and confirm server-side Markdown rendering doesn't disable sanitization or allow `javascript:` links post-sanitization.

### Decision
**False Positive — Properly Sanitized.** Do not flag `dangerouslySetInnerHTML` blindly; optionally verify unit tests cover `<script>` and `javascript:` payload stripping through `ProfileBio`.

---

## Case 4: Suspected Mass Assignment in ORM Update

### Initial Suspicion
Controller runs `await User.update(validatedInput, { where: { id: req.user.id } })`.

### Investigation
1. Inspect the route middleware pipeline: `validateBody(UpdateSettingsSchema)` runs right before the controller and assigns `req.validatedBody` from `UpdateSettingsSchema.parse(req.body)`.
2. Inspect `UpdateSettingsSchema` (`zod`): defines only `timezone` and `emailNotifications`, with Zod's default unknown-key stripping active (no `.passthrough()`).

### Decision
**False Positive — Protected Upstream.** The controller receives strictly allowlisted keys stripped of `role`, `isAdmin`, or `organizationId`.

---

## Case 5: Built-In Framework CSRF & Auto-Escaping Defaults

### Initial Suspicion
A full-stack Django 5 + React application has no custom `csrf_token` validation helper or manual `escapeHtml()` calls in its view controllers or React components.

### Investigation
1. Inspect `settings.py`: `django.middleware.csrf.CsrfViewMiddleware` is active in `MIDDLEWARE`, and state-changing views do not apply `@csrf_exempt`.
2. Inspect React components: Text values render directly via JSX expressions (`<p>{comment.body}</p>`), with no `dangerouslySetInnerHTML` or unsafe `href={userUrl}` sinks.

### Decision
**False Positive — Active Framework Protections.** Do not demand custom CSRF validators or redundant manual HTML escaping where framework defaults are active and unbypassed.
