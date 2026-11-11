# 10 — The Complete Deployment Lifecycle

> **Module:** 11 Deployment & Production · From a code change to users running it, and how to roll back. Steps marked *(dashboard)* happen outside the repository.

---

## 1. The lifecycle

```mermaid
flowchart TD
    A["1 · Change code locally<br/>(USE_SUPABASE=False)"] --> B["2 · Tests & checks<br/>manage.py test · tsc --noEmit · npm run lint"]
    B --> C{"Model change?"}
    C -- yes --> D["3 · makemigrations · review sqlmigrate"]
    C -- no --> E
    D --> E["4 · Commit (feat:/fix:…) and push to main"]
    E --> F{"Backend changed?"}
    F -- yes --> G["5 · Render build (dashboard):<br/>pip install · collectstatic · migrate (if configured)"]
    G --> H["6 · Render starts Gunicorn; health/first request"]
    F -- no --> I
    H --> I{"Frontend changed?"}
    I -- yes --> J["7 · Vercel build (dashboard):<br/>npm install · next build --webpack<br/>(NEXT_PUBLIC_API_URL inlined, sw.js generated)"]
    J --> K["8 · Vercel promotes the deployment"]
    I -- no --> L
    K --> L["9 · Users: next navigation loads new HTML;<br/>new service worker installs, skipWaiting + clientsClaim"]
    L --> M["10 · Verify in production"]
```

## 2. Pre-deploy checklist

| ✔ | Check | Command / place |
|---|---|---|
| ☐ | Backend tests pass (on SQLite) | `cd backend && USE_SUPABASE=False python manage.py test accounts` |
| ☐ | No missing migrations | `USE_SUPABASE=False python manage.py makemigrations --check --dry-run` |
| ☐ | Deployment checks | `DEBUG=False USE_SUPABASE=False python manage.py check --deploy` |
| ☐ | Frontend type-checks | `cd frontend && npx tsc --noEmit` |
| ☐ | Lint (8 known errors today; do not add more) | `npm run lint` |
| ☐ | Frontend builds | `npm run build` (note: regenerates `public/sw.js`) |
| ☐ | API change is backward compatible, or frontend ships at the same time | review |
| ☐ | New origins/hosts added to CORS / `ALLOWED_HOSTS` | settings.py / Render env |

## 3. Ordering rules

| Change | Order |
|---|---|
| New column the backend reads | Migrate DB → deploy backend → deploy frontend |
| Removing a column | Deploy backend that no longer uses it → migrate to drop it |
| New endpoint | Backend first, then the frontend that calls it |
| Renamed response field | Backend returns both names → frontend switches → backend drops the old one |
| `NEXT_PUBLIC_API_URL` change | New backend URL live → update Vercel env → redeploy frontend |

## 4. Post-deploy verification

1. Open the production site in a private window → log in.
2. Load Contacts, Transactions, Profile (watch Network for 4xx/5xx).
3. Create and delete a throwaway transaction (or use a test account).
4. DevTools → Application → Service Workers: the new worker is *activated*.
5. Render logs: no tracebacks after the deploy.

## 5. Rollback

| Layer | How *(dashboard)* |
|---|---|
| Frontend | Vercel → Deployments → previous deployment → "Promote" / "Instant Rollback" |
| Backend | Render → previous deploy → redeploy; or `git revert` + push |
| Database | Migrations are not rolled back automatically. Reverse with `migrate accounts <previous_number>` only if the migration's reverse is safe — `0006` is **not** cleanly reversible (`RunPython.noop`) |

## 6. Where each step is documented

| Step | Chapter |
|---|---|
| Tests | [12_TESTING_AND_DEBUGGING/02_BACKEND_TEST_SUITE_WALKTHROUGH.md](../12_TESTING_AND_DEBUGGING/02_BACKEND_TEST_SUITE_WALKTHROUGH.md) |
| Migrations | [07_DATABASE/06_MIGRATIONS.md](../07_DATABASE/06_MIGRATIONS.md) |
| Render | [04_RENDER_BACKEND_DEPLOYMENT.md](04_RENDER_BACKEND_DEPLOYMENT.md) |
| Vercel | [03_VERCEL_FRONTEND_DEPLOYMENT.md](03_VERCEL_FRONTEND_DEPLOYMENT.md) |
| Service worker updates | [08_PWA/03_CACHING_OFFLINE_AND_UPDATES.md](../08_PWA/03_CACHING_OFFLINE_AND_UPDATES.md) |
| When it breaks | [09_PRODUCTION_DEBUGGING.md](09_PRODUCTION_DEBUGGING.md) |
