# 07 — Frontend Route Protection

> **Module:** 05 Authentication & Security · **Source files:** [app/page.tsx](../../frontend/app/page.tsx), [lib/api.ts](../../frontend/lib/api.ts), [app/(main)/layout.tsx](../../frontend/app/%28main%29/layout.tsx), [dashboard/page.tsx](../../frontend/app/%28main%29/dashboard/page.tsx)

---

## 1. What "frontend route protection" can and cannot do

| Can | Cannot |
|---|---|
| Send logged-out users to `/login` instead of showing an empty, broken page | Stop anyone from calling the API directly |
| Skip the landing page for logged-in users | Hide data — the JavaScript bundle is public and every page is downloadable |
| Avoid flashing private UI after logout | Prove the token is valid (only the backend can verify the signature) |

Frontend protection is **UX**. Backend protection ([06_BACKEND_API_PROTECTION.md](06_BACKEND_API_PROTECTION.md)) is **security**.

## 2. What SpendLog actually does

There is **no** route guard component, no check in `app/(main)/layout.tsx`, and no `proxy.ts` (Next 16's renamed middleware). Protection emerges from three pieces:

### 2.1 Landing page redirect (logged-in users)

```tsx
// frontend/app/page.tsx:11-17
useEffect(() => {
    const access = localStorage.getItem("access");
    if (access) {
        router.replace("/transactions");
    }
}, [router]);
```

Only checks that *a* token string exists — not whether it is valid or expired. An expired token still redirects to `/transactions`, where the first API call triggers the refresh flow.

### 2.2 The API interceptor (logged-out users)

When a protected page loads without a usable session:

```mermaid
sequenceDiagram
    participant U as User opens /contacts directly
    participant P as ContactsPage
    participant AX as lib/api.ts
    participant API as Django
    U->>P: page renders (skeleton)
    P->>AX: useQuery → GET /contacts/ (no Authorization header)
    AX->>API: request
    API-->>AX: 401
    AX->>AX: no refresh token → clear storage
    AX->>U: window.location.href = "/login"
```

So `/contacts`, `/transactions`, `/profile` and the detail pages all redirect to `/login` — but only **after** the first API call fails. For a moment the user sees the page shell and a loading skeleton.

### 2.3 The legacy dashboard check

`/dashboard` (not linked any more) calls `getProtectedData()` and does `router.push("/login")` on error — the original Phase 1 "guard".

## 3. Behaviour matrix

| State | Visit `/` | Visit `/contacts` |
|---|---|---|
| Never logged in | Landing page | Skeleton → 401 → reload to `/login` |
| Valid tokens | → `/transactions` | Contacts |
| Access expired, refresh valid | → `/transactions` (silent refresh on first call) | Contacts (silent refresh) |
| Both expired | → `/transactions` → 401 → refresh 401 → `/login` | → `/login` |
| Logged out | Landing page | Skeleton → `/login` |
| Backend down | → `/transactions`, error state with Retry | Error state with Retry; Profile offers Logout |

## 4. Why a server-side guard would not work as built

A Next.js `proxy.ts` runs **on the server** before rendering and sees only cookies and headers. SpendLog keeps tokens in `localStorage`, which only browser JavaScript can read. To guard routes on the server you would have to move (at least) a session indicator into a cookie. The bundled Next.js docs also caution that Proxy "should not be used as a full session management or authorization solution" — at most an optimistic check.

## 5. Possible improvements *(suggestions)*

| Improvement | Effect |
|---|---|
| A small client guard in `app/(main)/layout.tsx` that redirects when `localStorage` has no `refresh` token | No skeleton flash for logged-out visitors |
| Redirect `/login` and `/signup` to `/transactions` when tokens exist | Consistent with the landing page |
| Exclude `/login/` from the refresh logic (F19) | Wrong passwords show their error instead of reloading |

## Check yourself
1. Name the three places that send users to `/login`.
2. What does the landing page's check *not* verify about the token?
3. Why can't a Next.js proxy read SpendLog's tokens?

## Related chapters
- [06_NEXTJS_FUNDAMENTALS.md §6](../03_FOUNDATION_CONCEPTS/06_NEXTJS_FUNDAMENTALS.md)
- [05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md](05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md)
