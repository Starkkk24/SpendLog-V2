# Phase 4 — Polish, PWA and First Deployment (2026-10-13 → 2026-10-19)

> **Module:** 01 Project Evolution · **Commits:** 6 (`34abbc2` … `423c7d1`) · **Status of facts:** Verified (git) unless marked

## 1. What was built

| Date | Commit | What changed |
|---|---|---|
| 10-13 | `34abbc2` | `EditTransactionModel.tsx` (1,906 lines) — editing moves into a modal on the detail page |
| 10-16 | `c6b1581` | Keypad overlap fix |
| 10-17 | `12f080b` | **PWA**: `app/manifest.ts`, `app/sw.ts`, `app/offline/page.tsx`, icons, Serwist in `next.config.ts`, `public/sw.js` generated |
| 10-17 | `9f02786` | **Production settings**: env-driven `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`; startup safety checks; `USE_SUPABASE` switch to PostgreSQL; WhiteNoise; `STATIC_ROOT`; `CORS_ALLOW_ALL_ORIGINS = True` replaced by an allow-list; Gunicorn, WhiteNoise, SimpleJWT and PyJWT added to requirements |
| 10-17 | `691ff5c` | `https://spendlog-v2.vercel.app` added to `CORS_ALLOWED_ORIGINS` — the first evidence that the frontend was live on Vercel |
| 10-19 | `423c7d1` | Usernames trimmed of leading/trailing spaces (signup serializer, login page) |

## 2. The production settings diff, explained

`9f02786` is the best single commit to study for "what changes between development and production". Before and after (values redacted):

| Setting | Before (development) | After |
|---|---|---|
| `SECRET_KEY` | `os.environ.get('SECRET_KEY')` with no check — a missing key silently became `None` | `os.environ.get("SECRET_KEY", "")`; startup raises `ValueError` if it is empty |
| `DEBUG` | `True` hard-coded | `os.environ.get("DEBUG", "True")` — still defaults to `True` |
| `ALLOWED_HOSTS` | Hard-coded list | Comma-separated env var with a local default |
| CORS | `CORS_ALLOW_ALL_ORIGINS = True` | Explicit `CORS_ALLOWED_ORIGINS` list |
| Database | SQLite only | SQLite, or PostgreSQL when `USE_SUPABASE=True` |
| Static files | `STATIC_URL` only | `STATIC_ROOT` + WhiteNoise compressed manifest storage |
| Dependencies | — | `gunicorn`, `whitenoise`, `djangorestframework_simplejwt`, `PyJWT` added |

> **Why it matters:** the missing `djangorestframework_simplejwt` line that `CODEBASE_STATE.md` warned about in August was fixed here — a fresh deploy server installs only what is in `requirements.txt`, so the deploy would have failed without it *(inferred: this is likely what prompted the fix)*.

Study the result in [04_BACKEND/02_SETTINGS_AND_MIDDLEWARE.md](../04_BACKEND/02_SETTINGS_AND_MIDDLEWARE.md) and [11_DEPLOYMENT_AND_PRODUCTION/06_ENVIRONMENT_VARIABLES.md](../11_DEPLOYMENT_AND_PRODUCTION/06_ENVIRONMENT_VARIABLES.md).

## 3. The PWA decision: cache nothing dynamic

The service worker shipped with an explicit comment:

```ts
// frontend/app/sw.ts (current file)
  // Deliberately no runtime caching:
  // authenticated pages and API responses must not be cached.
  runtimeCaching: [],
```

This is a security-minded choice: a cached API response could show one user's balances to the next person who logs in on the same device, or show stale money data. The cost is that SpendLog does not work offline beyond a friendly "You're offline" page. See [08_PWA/03_CACHING_OFFLINE_AND_UPDATES.md](../08_PWA/03_CACHING_OFFLINE_AND_UPDATES.md).

## 4. Concepts this phase introduced

| Concept | Where to study it |
|---|---|
| Web app manifest, service worker, offline fallback | [08_PWA](../08_PWA/01_PWA_FUNDAMENTALS.md) |
| Environment-driven settings, startup checks | [11_DEPLOYMENT_AND_PRODUCTION/06_ENVIRONMENT_VARIABLES.md](../11_DEPLOYMENT_AND_PRODUCTION/06_ENVIRONMENT_VARIABLES.md) |
| CORS allow-list | [11_DEPLOYMENT_AND_PRODUCTION/07_CORS_ALLOWED_HOSTS_AND_CSRF.md](../11_DEPLOYMENT_AND_PRODUCTION/07_CORS_ALLOWED_HOSTS_AND_CSRF.md) |
| WhiteNoise and Gunicorn | [11_DEPLOYMENT_AND_PRODUCTION/08_GUNICORN_AND_WHITENOISE.md](../11_DEPLOYMENT_AND_PRODUCTION/08_GUNICORN_AND_WHITENOISE.md) |
| SQLite ↔ PostgreSQL switch | [07_DATABASE/07_SQLITE_POSTGRESQL_AND_SUPABASE.md](../07_DATABASE/07_SQLITE_POSTGRESQL_AND_SUPABASE.md) |

Previous: [Phase 3](04_PHASE_03_TRANSACTIONS_AND_SETTLEMENT.md) · Next: [Phase 5](06_PHASE_05_OPTIMIZATION.md)
