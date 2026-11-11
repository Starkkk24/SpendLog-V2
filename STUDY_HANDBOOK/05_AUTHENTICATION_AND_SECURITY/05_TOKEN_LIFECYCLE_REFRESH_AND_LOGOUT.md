# 05 — Token Lifecycle: Refresh and Logout

> **Module:** 05 Authentication & Security · **Source files:** [lib/api.ts](../../frontend/lib/api.ts) (101 lines), [services/auth.ts:14-29](../../frontend/services/auth.ts#L14-L29), [profile/page.tsx:89-98](../../frontend/app/%28main%29/profile/page.tsx#L89-L98), [views.py:76-85](../../backend/accounts/views.py#L76-L85)

This is the authentication lifecycle diagram for the whole handbook.

---

## 1. Where the tokens live, from birth to death

| Moment | `access` | `refresh` | Code |
|---|---|---|---|
| Login succeeds | **written** | **written** | `services/auth.ts` `login()` |
| Every API call | read → `Authorization` header | — | `lib/api.ts` request interceptor |
| Access expires (401) | — | read → `POST /refresh/` | response interceptor |
| Refresh succeeds | **overwritten** | overwritten only if the server returns one (it does not; rotation is off) | response interceptor |
| Refresh rejected (4xx) | **deleted** | **deleted** | response interceptor → `/login` |
| No refresh token on a 401 | **deleted** | **deleted** | response interceptor → `/login` |
| Refresh fails with 5xx / network | kept | kept | response interceptor (since `67599a7`) |
| Logout | **deleted** | sent to `/logout/`, then **deleted** | `services/auth.ts` `logout()` |

## 2. The complete lifecycle

```mermaid
stateDiagram-v2
    [*] --> LoggedOut
    LoggedOut --> Active: login() 200 → store access + refresh
    Active --> Active: API call with valid access (≤ 10 min old)
    Active --> Refreshing: API call returns 401 (access expired)
    Refreshing --> Active: POST /refresh/ 200 → new access, retry request
    Refreshing --> LoggedOut: /refresh/ 4xx (refresh expired after 7 days, or blacklisted) → clear, go to /login
    Refreshing --> Active_Offline: /refresh/ 5xx or network error → keep tokens, request fails
    Active_Offline --> Refreshing: next API call (still 401)
    Active --> LoggedOut: logout() → blacklist refresh, clear storage and cache
```

## 3. The response interceptor, line by line

```ts
// frontend/lib/api.ts:8-99
let refreshPromise: Promise<string> | null = null;              // (1)

api.interceptors.response.use(
    (response) => response,                                     // (2)

    async (error) => {
        const originalRequest = error.config;                   // (3)

        if (
            error.response?.status !== 401 ||                   // (4)
            !originalRequest ||
            originalRequest._retry ||
            originalRequest.url?.includes("/refresh/")
        ) {
            return Promise.reject(error);
        }

        originalRequest._retry = true;                          // (5)

        const refresh = localStorage.getItem("refresh");

        if (!refresh) {                                          // (6)
            localStorage.removeItem("access");
            localStorage.removeItem("refresh");
            window.location.href = "/login";
            return Promise.reject(error);
        }

        try {
            if (!refreshPromise) {                               // (7)
                refreshPromise = axios
                    .post(`${process.env.NEXT_PUBLIC_API_URL}/refresh/`, { refresh })   // (8)
                    .then((response) => {
                        const newAccess = response.data.access;
                        localStorage.setItem("access", newAccess);
                        if (response.data.refresh) {
                            localStorage.setItem("refresh", response.data.refresh);
                        }
                        return newAccess;
                    })
                    .finally(() => {
                        refreshPromise = null;                    // (9)
                    });
            }

            const newAccess = await refreshPromise;              // (10)
            originalRequest.headers.Authorization = `Bearer ${newAccess}`;
            return api(originalRequest);                         // (11)
        } catch (refreshError) {
            const status = axios.isAxiosError(refreshError)
                ? refreshError.response?.status
                : undefined;

            if (status !== undefined && status < 500) {          // (12)
                localStorage.removeItem("access");
                localStorage.removeItem("refresh");
                window.location.href = "/login";
            }

            return Promise.reject(refreshError);                 // (13)
        }
    }
);
```

| # | Explanation |
|---|---|
| 1 | A module-level variable shared by every request in the tab. Holds the in-flight refresh, if any. |
| 2 | Success handler: pass responses through untouched. |
| 3 | `error.config` is the configuration of the request that failed — enough to replay it. |
| 4 | Only handle a 401 that has not been retried and is not itself the refresh call. Everything else (400, 403, 404, 500, network errors) is passed straight to the caller. The `/refresh/` guard prevents an infinite loop. |
| 5 | Mark this request so a second 401 after retrying is not refreshed again. |
| 6 | No refresh token → the session cannot be recovered → clear and full reload to `/login`. **This also fires on a wrong password at `/login/` (F19)**. |
| 7 | **De-duplication.** If five queries fail at once with 401 (common when a page mounts several `useQuery`s after the token expired), only the first starts a refresh; the other four await the same promise. Without this, five refresh calls would race. Added in `9f8923c`. |
| 8 | Uses the **plain `axios`** import, not the `api` instance, so this call skips both interceptors (no stale `Authorization` header, no recursive refresh). |
| 9 | Clear the shared promise when done (success or failure) so the next expiry starts a new refresh. |
| 10 | Wait for the new access token. |
| 11 | Replay the original request through `api` with the new token. Its result becomes the result of the original call — the component never knew a refresh happened. |
| 12 | Since `cd0a08b`: **any 4xx** from `/refresh/` (401 expired/blacklisted, 400 malformed) ends the session. 5xx and network errors (`status === undefined`) do **not** — the comment mentions a cold start; the Profile page keeps a Logout button even in its error state. |
| 13 | Either way, reject so the caller's `catch` / TanStack Query's error state runs. |

### Why `window.location.href` and not `router.push`

`lib/api.ts` is a plain module, outside React — it has no access to the Next.js router. A full reload is also *safer*: it wipes the in-memory TanStack Query cache, so the previous user's contacts and balances cannot be shown to whoever logs in next.

## 4. Logout

```ts
// frontend/services/auth.ts:14-29
export async function logout(){
    const refresh = localStorage.getItem("refresh");
    try {
        if (refresh) {
            await api.post("/logout/", { refresh });
        }
    } catch (error) {
        console.error(error);
    } finally {
        localStorage.removeItem('access');
        localStorage.removeItem('refresh');
    }
}
```

```tsx
// frontend/app/(main)/profile/page.tsx:89-98
async function handleLogout() {
    try {
        await logout();
    } catch (error) {
        console.error("Logout failed:", error);
    } finally {
        queryClient.clear();          // drop every cached query
        router.push("/login");
    }
}
```

| Step | Purpose |
|---|---|
| `POST /logout/ {refresh}` | Server-side: blacklist the refresh token so it cannot mint new access tokens, even if it was copied elsewhere |
| `catch` → `console.error` | A failed request (server down) must not trap the user in a logged-in state |
| `finally` → remove both tokens | Always log out locally |
| `queryClient.clear()` | Remove cached data so the next user on this device sees nothing from the previous one (comment in the legacy dashboard: "Don't leak the cached user, contacts or balances to the next login") |
| `router.push("/login")` | Client navigation (the cache is already cleared) |

### What logout does not do
- It does not invalidate the access token — it stays valid for up to 10 minutes (Verified (run)). Anyone who copied it can still call the API until it expires.
- It does not log out other devices. Each device has its own refresh token; only this one is blacklisted.

## 5. Timeline of a typical day

| Time | Event | Network |
|---|---|---|
| 09:00 | Log in | `POST /login/` → access A1 (expires 09:10), refresh R (expires in 7 days) |
| 09:05 | Open contacts | `GET /contacts/` with A1 → 200 |
| 09:30 | Open profile (A1 expired) | `GET /protected/` 401 + `GET /profile/balance/` 401 → **one** `POST /refresh/` → A2 → both retried → 200 |
| 13:00 | Phone was offline; refresh attempt fails with a network error | tokens kept; page shows an error state; user retries later |
| Day 8, 09:01 | R expired | any request 401 → `/refresh/` 401 → tokens cleared → `/login` |

> **Try it (milestone M5):** log in, wait 10 minutes (or temporarily set `ACCESS_TOKEN_LIFETIME` to 1 minute locally), open DevTools → Network, and navigate. You will see a 401, a `refresh/` call, and the original request repeated.

## Related chapters
- [06_FRONTEND/05_AXIOS_CLIENT_AND_INTERCEPTORS.md](../06_FRONTEND/05_AXIOS_CLIENT_AND_INTERCEPTORS.md)
- [03_JWT_FUNDAMENTALS.md](03_JWT_FUNDAMENTALS.md)
- [09_FEATURE_WALKTHROUGHS/01_AUTHENTICATION_SESSION.md](../09_FEATURE_WALKTHROUGHS/01_AUTHENTICATION_SESSION.md)
