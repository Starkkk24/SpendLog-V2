# 04 — Frontend Questions (Next.js / React / Axios / TanStack Query)

> **Module:** 13 Interview Preparation

---

### Beginner

**Q1. What does `"use client"` mean, and why do most SpendLog pages use it?**
It marks a client component — rendered and run in the browser, able to use state, effects and browser APIs. SpendLog pages need `useState`, `useQuery`, `useRouter` and (through Axios) `localStorage`.

**Q2. What are `(auth)` and `(main)`?**
Route groups: folders that organise routes without appearing in the URL. `(main)` gives its pages a shared layout with the bottom navigation and fetch progress bar.

**Q3. Why separate `services/` from components?**
One function per endpoint keeps URLs and request shapes in one place, makes components read like intentions, and ensures every call goes through the configured Axios instance.

**Q4. What is a controlled input?**
An input whose `value` comes from React state and whose `onChange` updates that state — e.g. the login fields.

### Intermediate

**Q5. Explain SpendLog's Axios interceptors.**
Request: read `access` from `localStorage` and set `Authorization: Bearer`. Response: on a 401 that is not a retry and not `/refresh/`, use the stored refresh token to get a new access token — one shared promise for parallel failures — then replay the request. A 4xx from refresh clears tokens and reloads `/login`; a 5xx or network error keeps the session. [Details](../06_FRONTEND/05_AXIOS_CLIENT_AND_INTERCEPTORS.md)

**Q6. Why does the refresh call use plain `axios` rather than the `api` instance?**
To bypass the interceptors: no stale `Authorization` header and no recursive refresh if `/refresh/` itself returns 401.

**Q7. What is a query key? Give SpendLog examples.**
The identity of cached server data: `["contacts"]`, `["transaction", 12]`, `["contactBalance", 4, false]`, `["profileBalance"]`. A key must include every variable the fetch depends on.

**Q8. How does SpendLog update the UI after a write?**
It awaits the service call and then calls `invalidateQueries` on key prefixes; active queries refetch. The edit modal additionally writes the PATCH response into `["transaction", id]` with `setQueryData`.

**Q9. Explain `staleTime` vs `gcTime` with SpendLog's values.**
`staleTime` 2 min: data is reused without requests for 2 minutes. `gcTime` 10 min: unused data stays cached for 10 minutes after the last component using it unmounts.

**Q10. Why does `ShareStatementSheet` use `keepPreviousData`?**
Changing a filter makes a new key; without it the preview would blank while loading.

### Advanced

**Q11. Why does `lib/api.ts` redirect with `window.location.href` instead of `router.push`?**
It is a plain module outside React with no router access, and a full reload wipes the in-memory query cache so the next user cannot see the previous user's data.

**Q12. What is wrong with the login page's error handling? (F19)**
A wrong password returns 401; the response interceptor treats any 401 as an expired session, finds no refresh token, and reloads `/login`, losing the toast and the typed username. Fix: exclude `/login/` from the refresh logic, or return 400 for bad credentials.

**Q13. How are split amounts kept exact on the client?**
Expressions are evaluated with a safe parser (no `eval`); equal splits are computed in integer paise and the remainder paise distributed one by one; amounts are sent as two-decimal strings, and the backend compares Decimals exactly.

**Q14. How would you add route protection without the skeleton flash?**
A small client guard in the `(main)` layout that checks for a refresh token before rendering children; or move the refresh token to an `HttpOnly` cookie and add an optimistic check in `proxy.ts` (Next 16's renamed middleware).

**Q15. What would you test first on the frontend?**
`lib/statement.ts` and the split helpers (pure functions, easy unit tests), then `lib/api.ts` refresh behaviour with a mocked Axios adapter.

## Related chapters
- [06_FRONTEND](../06_FRONTEND/01_FRONTEND_FILE_TREE.md)
