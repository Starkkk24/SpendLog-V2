# 05 — The Axios Client and Its Interceptors

> **Module:** 06 Frontend · **Source file:** [frontend/lib/api.ts](../../frontend/lib/api.ts) (101 lines) · **Read time:** 40 minutes

`lib/api.ts` is the single doorway between the frontend and the backend. Every service imports it. This chapter explains Axios from zero, then the file, then traces one real request through it.

---

## 1. What an HTTP client is, and why Axios

The browser's built-in `fetch()` can send requests, but you must handle JSON, base URLs, headers and error statuses yourself. Axios is a library that adds:

| Feature | `fetch` | Axios |
|---|---|---|
| JSON request body | `JSON.stringify` + header by hand | automatic |
| JSON response | `await res.json()` | `response.data` already parsed |
| HTTP errors (4xx/5xx) | **resolve** normally (`res.ok === false`) | **reject** — you land in `catch` |
| Base URL | concatenate yourself | `baseURL` option |
| Shared defaults | none | `axios.create({...})` instances |
| Run code before every request / after every response | wrap `fetch` yourself | **interceptors** |
| Query parameters | build the string | `params` option |

SpendLog used `fetch` in Phase 1 (`fetchWithAuth`) and moved to Axios in August 2026 (`3c42192`), mainly for interceptors *(inferred from the diff)*.

## 2. The instance: `axios.create`

```ts
// lib/api.ts:2-6
import axios from "axios";

const api = axios.create({
    baseURL: process.env.NEXT_PUBLIC_API_URL,
});
```

| Concept | Meaning |
|---|---|
| `axios` (default import) | The global Axios object, with default settings |
| `axios.create(config)` | A **new, separate** Axios object with its own defaults and its own interceptors |
| `baseURL` | Prepended to every relative URL: `api.get("/contacts/")` → `<NEXT_PUBLIC_API_URL>/contacts/` |
| `process.env.NEXT_PUBLIC_API_URL` | Replaced with a literal string **at build time** by Next.js (from `frontend/.env.local` locally, from Vercel's settings in production) |

Why a separate instance? So the interceptors apply only to SpendLog API calls, and so the refresh call can deliberately use the *plain* `axios` object to bypass them.

> **Watch out:** if `NEXT_PUBLIC_API_URL` is not set at build time, `baseURL` is `undefined` and requests go to the frontend's own origin (Vercel), which returns its 404 HTML page. The refresh call builds `` `${undefined}/refresh/` `` = `"undefined/refresh/"`. Both fail in confusing ways — always check this variable first when "nothing works" after a deploy.

## 3. Interceptors: the concept

```mermaid
flowchart LR
    C["service: api.get('/contacts/')"] --> RI["request interceptor(s)<br/>modify config"] --> NET(("network")) --> RES{"status 2xx?"}
    RES -- yes --> OK["response interceptor<br/>success handler"] --> C2["service receives response"]
    RES -- no --> ERR["response interceptor<br/>error handler"] --> D{"handled?"}
    D -- "retry / recover" --> C2
    D -- "reject" --> C3["service's await throws"]
```

- A **request interceptor** receives the request `config` and must return it (possibly modified).
- A **response interceptor** has two functions: one for success, one for errors. The error function may *recover* (return a response, e.g. by retrying) or *reject* (re-throw).

## 4. The request interceptor

```ts
// lib/api.ts:11-21
api.interceptors.request.use((config) => {
    if (typeof window !== "undefined") {
        const token = localStorage.getItem("access");

        if (token) {
            config.headers.Authorization = `Bearer ${token}`;
        }
    }

    return config;
});
```

| Line | Purpose |
|---|---|
| `api.interceptors.request.use(fn)` | Register `fn` to run before every request made with `api` |
| `typeof window !== "undefined"` | `localStorage` exists only in browsers. Next.js may evaluate modules on the server during rendering; this guard prevents a `ReferenceError` there (added in `9f8923c`) |
| `localStorage.getItem("access")` | Read the token **fresh on every request** — so a token refreshed by another request is picked up immediately |
| `config.headers.Authorization = …` | Add the header Django's `JWTAuthentication` reads |
| `if (token)` | No header at all when logged out (an empty `Bearer` would be rejected) |
| `return config` | Required — Axios sends whatever config the interceptor returns |

## 5. The response interceptor (summary)

The full line-by-line walkthrough is in [05_AUTHENTICATION_AND_SECURITY/05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md §3](../05_AUTHENTICATION_AND_SECURITY/05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md). In short:

| Error | Interceptor action | Caller sees |
|---|---|---|
| Not a 401 (400, 403, 404, 500, network) | pass through | rejection with the original error |
| 401 on `/refresh/` itself, or already retried | pass through | rejection |
| 401, no refresh token stored | clear tokens, full reload to `/login` | rejection (page then reloads) |
| 401, refresh succeeds | store new access token, **replay the request** | the replayed request's normal result |
| 401, refresh returns 4xx | clear tokens, full reload to `/login` | rejection |
| 401, refresh fails with 5xx / network | keep tokens | rejection with the refresh error |

Two design details worth remembering:

1. **`refreshPromise`** — a module-level variable so that many simultaneous 401s share one refresh request.
2. **The refresh uses plain `axios.post`**, not `api.post`, so it is not intercepted (no stale token header, no recursion).

## 6. A request traced end to end

Settling ₹50 of Meghnaa's share on the transaction detail page, with an access token that expired a minute ago:

| # | Where | What happens |
|---|---|---|
| 1 | `TransactionDetailPage` | User taps **Settle Amount**; `handleSettleAmount()` runs `await settleSplit(7, Number("50"))` |
| 2 | `services/transactions.ts` | `api.post("/transaction-splits/7/settle/", { amount: 50 })` |
| 3 | request interceptor | adds `Authorization: Bearer <expired A1>` |
| 4 | browser | CORS preflight `OPTIONS` (the request has a JSON body and an `Authorization` header) → Django's `CorsMiddleware` answers 200 |
| 5 | Django | `JWTAuthentication` → token expired → **401** |
| 6 | response interceptor | 401, not retried, not `/refresh/`; refresh token exists → no refresh in flight → `axios.post(".../refresh/", {refresh})` |
| 7 | Django | `TokenRefreshView` → 200 `{access: A2}` |
| 8 | interceptor | `localStorage.access = A2`; set `Authorization: Bearer A2` on the original config; `return api(originalRequest)` |
| 9 | request interceptor (again) | reads `localStorage` → A2 (same value) |
| 10 | Django | `settle_split_view` → 200 `{settled_amount: 50, …}` |
| 11 | page | `await` resolves; `invalidateTransactionAndFinancialData()` refetches the detail, list and balances; sheet closes |

In DevTools you would see: `OPTIONS settle/`, `POST settle/ 401`, `OPTIONS refresh/`, `POST refresh/ 200`, `POST settle/ 200`, then refetch GETs.

## 7. Configuration SpendLog does not set

| Option | Default | Consider |
|---|---|---|
| `timeout` | none (wait forever) | e.g. `timeout: 15000` so a sleeping server does not hang the UI indefinitely |
| `withCredentials` | false | Only needed for cookie auth |
| `headers.common["Content-Type"]` | set automatically for objects | — |
| Retry on network errors | none (TanStack Query retries GETs once) | — |

## 8. Exercise

On a scratch branch, add `console.log` lines at steps 3, 6 and 8, set `ACCESS_TOKEN_LIFETIME` to `timedelta(seconds=30)` in local settings, log in, wait 40 seconds and open the profile page. You should see **one** refresh even though two queries (`currentUser`, `profileBalance`) failed together. Then comment out the `if (!refreshPromise)` guard and see two refreshes. Revert both changes.

## Related chapters
- [04_SERVICES_AND_API_ABSTRACTION.md](04_SERVICES_AND_API_ABSTRACTION.md)
- [08_ERROR_HANDLING.md](08_ERROR_HANDLING.md)
- [02_SYSTEM_ARCHITECTURE/06_REQUEST_RESPONSE_LIFECYCLE.md](../02_SYSTEM_ARCHITECTURE/06_REQUEST_RESPONSE_LIFECYCLE.md)
