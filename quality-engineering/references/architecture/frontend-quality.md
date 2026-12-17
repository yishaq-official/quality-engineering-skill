# Frontend Quality

## Purpose and Scope

Frontend applications run in an **untrusted client environment** over unpredictable networks and diverse devices. Frontend quality engineering balances user-facing correctness, predictable state, browser security hygiene, accessibility, and rendering performance—while avoiding heavy client-side architectural complexity when simple server or local state suffices.

---

## Key Frontend Engineering Dimensions

### 1. Component Boundaries and State Proportionality
Match state mechanisms to where the state actually lives:

- **Local UI state** (modal open/closed, active tab, draft input): Keep inside the component.
- **URL / router state** (filters, search query, pagination, selected item ID): Store in URL params so links are shareable, refresh-safe, and back-button friendly.
- **Server-cache state** (fetched API data, loading/error/revalidation): Manage via lightweight data-fetching hooks or server components rather than mirroring API responses manually into a global Redux/store.
- **Global client state** (authenticated user UI context, theme, multi-step unsaved workspace): Reserve global stores only for genuinely shared, client-owned state.

### 2. Async Data Fetching, Race Conditions, and UI Resilience
- Handle **all four UI states**: loading, empty, error (with recovery action), and populated.
- Guard against **stale async responses** (e.g., user types `"ab"` then `"abc"` in search, and the slower `"ab"` response resolves last and overwrites `"abc"`). Use `AbortController` or request-sequence/query-cache cancellation.
- Avoid request waterfalls where sibling components sequentially fetch data that could be loaded in parallel or together.

### 3. Forms, Validation, and Client-Server Trust Boundaries
- Client-side validation improves **user experience** (instant field errors, disabled double-submits) but provides **zero security enforcement**—every input, state transition, and permission check must still be validated server-side.
- Disable or debounce submit buttons during in-flight mutations to prevent accidental duplicate submissions, paired with backend idempotency where critical.

### 4. Browser-Layer Security Hygiene
Frontend code sits directly at the browser security boundary:

- **XSS sinks:** Treat `dangerouslySetInnerHTML`, `v-html`, `innerHTML`, `document.write`, and raw HTML template concatenation as high-risk sinks. Prefer declarative text rendering; if rich HTML is genuinely required, sanitize with a well-maintained sanitizer (e.g., DOMPurify) configured restrictively.
- **URL injection (`javascript:` / `data:` schemes):** Validate user-supplied URLs rendered in `<a href>` or redirects to allow only safe protocols (`http:`, `https:`, relative paths).
- **Sensitive data in client bundles/storage:** Never embed private API secrets in frontend bundles (`VITE_`, `NEXT_PUBLIC_`, etc. are public). Understand XSS exposure trade-offs of storing long-lived tokens in `localStorage`/`sessionStorage` versus `HttpOnly` cookies.

### 5. Performance and Bundle Discipline
- Avoid premature `useMemo`/`useCallback` everywhere—measure or look for genuine hot paths (large lists without virtualization, expensive synchronous transforms on every keystroke, cascading context re-renders).
- Watch for heavy third-party libraries imported purely for trivial utilities (e.g., shipping huge date/utility bundles for one format call).

### 6. Accessibility and Semantic HTML
- Use native elements (`<button>`, `<a href>`, `<label for>`, `<form>`) before reaching for clickable `<div>` elements with manual `aria-*` patches.
- Ensure keyboard navigation, visible focus states, and meaningful form error announcements.

---

## How to Investigate Frontend Code

1. **Inspect state and data flow:** Identify where server data enters the UI, how mutations update UI state, and whether stale-response races or double-submit bugs exist.
2. **Search for dangerous sinks and client secrets:** Check for raw HTML injection sinks, unvalidated redirect targets (`window.location = ...`), and environment variables exposed to client builds.
3. **Review loading/failure paths:** Check what the user sees when an API returns `401`, `403`, `422`, `500`, or times out—does the UI fail gracefully or freeze on an infinite spinner?
4. **Check server-side dependency assumptions:** Never recommend backend rate limiting, DB schemas, or microservices when reviewing a purely static/client-only frontend app without a backend.

---

## Practical Example: Stale Search Race & Unsafe HTML Sink

### Flawed Implementation (React / TypeScript)

```tsx
function UserSearch() {
  const [query, setQuery] = useState("");
  const [resultsHtml, setResultsHtml] = useState("");

  useEffect(() => {
    fetch(`/api/search?q=${query}`)
      .then((r) => r.text())
      .then((html) => setResultsHtml(html));
  }, [query]);

  return (
    <div>
      <input value={query} onChange={(e) => setQuery(e.target.value)} />
      <div dangerouslySetInnerHTML={{ __html: resultsHtml }} />
    </div>
  );
}
```

**Why it is flawed:**
1. Query parameter `query` is not URL-encoded (`encodeURIComponent`), allowing query-string injection/truncation.
2. No `AbortController` or error handling—out-of-order responses overwrite newer searches, and failed requests fail silently.
3. Renders raw server/search HTML via `dangerouslySetInnerHTML`, exposing the app to XSS if input or stored values are unsanitized.

### Improved Implementation (React / TypeScript)

```tsx
function UserSearch() {
  const [query, setQuery] = useState("");
  const [items, setItems] = useState<SearchItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    setError(null);

    fetch(`/api/search?q=${encodeURIComponent(query)}`, { signal: controller.signal })
      .then((res) => {
        if (!res.ok) throw new Error(`Search failed (${res.status})`);
        return res.json() as Promise<SearchItem[]>;
      })
      .then(setItems)
      .catch((err) => {
        if (err.name !== "AbortError") setError("Unable to load results.");
      });

    return () => controller.abort();
  }, [query]);

  return (
    <div>
      <label htmlFor="user-search">Search users</label>
      <input id="user-search" value={query} onChange={(e) => setQuery(e.target.value)} />
      {error && <p role="alert">{error}</p>}
      <ul>
        {items.map((item) => (
          <li key={item.id}>{item.displayName}</li>
        ))}
      </ul>
    </div>
  );
}
```

**Why it is appropriate:** Encodes query params, cancels superseded requests cleanly via `AbortController`, surfaces accessible error feedback (`role="alert"`), associates `<label>` with `<input>`, and renders structured JSON via JSX auto-escaping instead of raw HTML.

**How to verify:** Test rapid typing (confirm earlier requests abort), simulated network/500 failure (error banner renders), and special characters like `&`, `<script>`, `#` in search input.

---

## Common False Positives

- **Flagging prop drilling across 2–3 component levels as needing Redux/Zustand:** Passing props or composing children explicitly is simpler and more traceable than introducing a global store prematurely.
- **Demanding backend controls inside a pure static frontend repository:** Evaluate only the client codebase and its stated API boundaries; note backend assumptions honestly without inventing missing server infrastructure.
- **Flagging `dangerouslySetInnerHTML` blindly without checking sanitization:** If the input comes from a trusted static build-time template or is passed immediately through a properly configured sanitizer, investigate before reporting.

---

## Related References

- [software-engineering-principles.md](../engineering-foundations/software-engineering-principles.md) — Component modularity and avoiding unnecessary abstractions.
- [api-design.md](./api-design.md) — Predictable backend contracts consumed by frontend clients.
- [application-architecture.md](./application-architecture.md) — Trust boundaries between client and server.
- [secrets-management.md](../security/secrets-management.md) — Distinguishing intentionally public client keys from private server secrets in frontend bundles.
