# Phase 1 — Foundations and Authentication (2026-04-21 → 2026-05-04)

> **Module:** 01 Project Evolution · **Commits:** 16 (`88d83d7` … `092ce4b`) · **Status of facts:** Verified (git) unless marked

## 1. What was built

| Date | Commit | What changed |
|---|---|---|
| 04-21 | `cfdd208` | `django-admin startproject backend` output: `settings.py`, `urls.py`, `wsgi.py`, `asgi.py`, `manage.py`, `requirements.txt`. `db.sqlite3` and `__pycache__` were committed by accident. |
| 04-22 | `2541682` | The `accounts` app and `LoginAPI` (JWT login). A commented-out `TokenObtainPairView` route still exists in today's [urls.py:21-25](../../backend/backend/urls.py#L21-L25) — the custom view replaced SimpleJWT's ready-made one. |
| 04-27 | `0994e5d` | `SignupAPI` (an early version inside views.py; the serializer came in Phase 2). |
| 04-28 | `af9f61a` | "Route protection": `protected_view` with `@permission_classes([IsAuthenticated])` and the `/protected/` URL — the first endpoint that required a token. |
| 04-29 | `d92e12d`, `6dadc11`, `e2f2e0a` | Clean-up: `.gitignore` added, `__pycache__` and `db.sqlite3` untracked. |
| 04-29 | `7ead30f` | `SECRET_KEY` moved to `.env`. |
| 04-29 | `6425a37` | `/refresh/` (SimpleJWT `TokenRefreshView`) and `LogoutAPI`, plus the `token_blacklist` app. |
| 05-03 | `5e8b105` | `create-next-app` output and the first login page. |
| 05-04 | `4407fbc` … `092ce4b` | Signup page, a dashboard with logout, landing-page buttons, and the first automatic token refresh. |

## 2. What the code looked like then

The first auto-refresh (`092ce4b`) used `fetch`, not Axios, and a hard-coded URL:

```ts
// frontend/lib/api.ts at commit 092ce4b (historical, not current code)
export async function fetchWithAuth(url: string, options: any = {}) {
  let access = localStorage.getItem("access");
  let res = await fetch(url, { ...options, headers: { ...options.headers, Authorization: `Bearer ${access}` } });

  if (res.status === 401) {
    const refresh = localStorage.getItem("refresh");
    const refreshRes = await fetch("http://127.0.0.1:8000/refresh/", { /* POST { refresh } */ });
    if (refreshRes.ok) { /* save new access, retry once */ }
    else { localStorage.clear(); window.location.href = "/login"; }
  }
  return res;
}
```

Compare with today's [lib/api.ts](../../frontend/lib/api.ts): the *idea* (attach token → on 401 refresh → retry once → else go to login) survived, but the mechanism moved into Axios interceptors, the URL into `NEXT_PUBLIC_API_URL`, concurrent refreshes were de-duplicated, and network/5xx failures stopped logging people out. That evolution is explained in [05_AUTHENTICATION_AND_SECURITY/05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md](../05_AUTHENTICATION_AND_SECURITY/05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md).

## 3. Concepts this phase introduced

| Concept | Where to study it |
|---|---|
| Django project vs app | [04_BACKEND/01_DJANGO_PROJECT_STRUCTURE.md](../04_BACKEND/01_DJANGO_PROJECT_STRUCTURE.md) |
| Class-based `APIView` with a `post()` method | [04_BACKEND/05_CLASS_BASED_VIEWS_AND_APIVIEW.md](../04_BACKEND/05_CLASS_BASED_VIEWS_AND_APIVIEW.md) |
| Function view with `@api_view` and `@permission_classes` | [04_BACKEND/04_FUNCTION_BASED_VIEWS.md](../04_BACKEND/04_FUNCTION_BASED_VIEWS.md) |
| JWT access + refresh, blacklist | [05_AUTHENTICATION_AND_SECURITY/03_JWT_FUNDAMENTALS.md](../05_AUTHENTICATION_AND_SECURITY/03_JWT_FUNDAMENTALS.md) |
| Secrets in environment variables | [11_DEPLOYMENT_AND_PRODUCTION/06_ENVIRONMENT_VARIABLES.md](../11_DEPLOYMENT_AND_PRODUCTION/06_ENVIRONMENT_VARIABLES.md) |
| Next.js route groups `(auth)` and `(main)` | [06_FRONTEND/02_NEXTJS_APP_ROUTER.md](../06_FRONTEND/02_NEXTJS_APP_ROUTER.md) |

## 4. Lessons visible in the history

1. **Authentication first is a sound order.** Every later endpoint depends on `request.user`; building it first meant contacts and transactions could be scoped to their owner from day one.
2. **Commit a `.gitignore` before anything else.** Two of the 16 commits exist only to undo accidentally tracked files.
3. **Watch out: the early `SECRET_KEY` is in history.** It was moved to `.env` on 04-29 (`7ead30f`), but the original value remains in old commits, so anyone with the repository can read it. It must never be used in production. The current settings cannot protect you here: they refuse to start without a key, and refuse exactly one placeholder (`"django-insecure-change-me"`), but they cannot tell that an old leaked key was reused. See [05_AUTHENTICATION_AND_SECURITY/09_SECURITY_REVIEW.md](../05_AUTHENTICATION_AND_SECURITY/09_SECURITY_REVIEW.md).

## 5. What still remains from this phase

- `LoginAPI`, `SignupAPI`, `LogoutAPI`, `protected_view` — all still in [views.py](../../backend/accounts/views.py), little changed.
- `app/(main)/dashboard/page.tsx` — still reachable at `/dashboard` but no longer linked. The app now lands on `/transactions`.
- `getProtectedData()` in `services/auth.ts`, now duplicated by `getCurrentUser()` (both call `/protected/`).

Next phase: [03_PHASE_02_DATA_MODEL_AND_CONTACTS.md](03_PHASE_02_DATA_MODEL_AND_CONTACTS.md)
