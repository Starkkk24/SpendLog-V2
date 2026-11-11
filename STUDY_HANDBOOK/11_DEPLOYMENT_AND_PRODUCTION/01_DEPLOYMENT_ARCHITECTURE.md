# 01 — Deployment Architecture

> **Module:** 11 Deployment & Production · This is the deployment architecture diagram for the handbook.
> **Verification note:** the repository contains **no** hosting configuration files (`vercel.json`, `render.yaml`, `Procfile`, Dockerfile, CI workflows). What is verified comes from code that *reacts* to the hosts (CORS origin, `RENDER_EXTERNAL_HOSTNAME`, `USE_SUPABASE`). Dashboard settings are **Not verifiable from repo** and are presented as "what to check".

---

## 1. The three hosts

```mermaid
flowchart LR
    Dev["Developer<br/>git push origin main"] --> GH[("GitHub<br/>Starkkk24/SpendLog-V2")]
    GH -. "deploy hook / integration<br/>(inferred)" .-> VC
    GH -. "deploy hook / integration<br/>(inferred)" .-> RD

    subgraph VC["Vercel — frontend"]
        VB["next build --webpack<br/>(NEXT_PUBLIC_API_URL inlined)"]
        VS["Serves HTML, JS, CSS, /sw.js,<br/>/manifest.webmanifest"]
        VB --> VS
    end

    subgraph RD["Render — backend"]
        RB["pip install -r requirements.txt<br/>collectstatic · migrate? (not in repo)"]
        RG["Gunicorn → backend.wsgi:application<br/>WhiteNoise for /static/"]
        RB --> RG
    end

    subgraph SB["Supabase — database"]
        SP["Pooler (port 6543, inferred)"]
        PG[("PostgreSQL")]
        SP --> PG
    end

    User(["User's browser / PWA"]) -- "https://spendlog-v2.vercel.app" --> VS
    User -- "HTTPS JSON + Bearer token<br/>(CORS-checked)" --> RG
    RG -- "SSL (sslmode=require)" --> SP
```

## 2. What runs where

| Host | Runs | Evidence | Status |
|---|---|---|---|
| **Vercel** | The Next.js app at `https://spendlog-v2.vercel.app` | Origin in `CORS_ALLOWED_ORIGINS` (`691ff5c`) | Verified (code) |
| **Render** | Django via Gunicorn | `RENDER_EXTERNAL_HOSTNAME` handling (`7779a9d`); `gunicorn` and `whitenoise` in requirements | Verified (code); start command Not verifiable from repo |
| **Supabase** | PostgreSQL | `USE_SUPABASE` switch, `sslmode=require`, pooler port default | Verified (code) |
| **GitHub** | Source of truth | `origin` remote | Verified (git) |

## 3. Two independent deployments

The frontend and backend deploy separately. Consequences:

| Situation | Effect |
|---|---|
| Backend change that alters an API response | Frontend may break until it is updated — deploy backend first and keep changes backward-compatible |
| New model fields | Migrations must reach Supabase **before** the new backend code serves traffic |
| `NEXT_PUBLIC_API_URL` changes | Requires a **frontend rebuild** (inlined at build time) |
| Backend URL changes | Update Vercel's env var *and* rebuild; the backend's own `ALLOWED_HOSTS` too |
| New frontend domain (custom domain, preview URL) | Add it to `CORS_ALLOWED_ORIGINS` and redeploy the backend |

## 4. Request path in production

1. Browser → Vercel: page HTML + JS (from the CDN; cached code may come from the service worker).
2. Browser → Render: `OPTIONS` preflight (cached by the browser for a while), then the real request with `Authorization: Bearer …`.
3. Render's proxy terminates TLS → Gunicorn worker → Django middleware → view.
4. Django → Supabase pooler over TLS → PostgreSQL.
5. Response back; `CorsMiddleware` adds `Access-Control-Allow-Origin: https://spendlog-v2.vercel.app`.

## 5. Local vs production

| Aspect | Local | Production |
|---|---|---|
| Frontend server | `next dev --webpack` on port 3000 (also reachable on LAN IPs listed in `allowedDevOrigins`) | Vercel |
| Service worker | Disabled (`NODE_ENV !== "production"`) | Enabled |
| API URL | `frontend/.env.local` → `NEXT_PUBLIC_API_URL` | Vercel environment variable |
| Backend server | `python manage.py runserver` (port 8000) | Gunicorn on Render |
| `DEBUG` | `True` (default when unset) | Must be `False` |
| Database | SQLite unless `USE_SUPABASE=True` (**currently `True` in `backend/.env`**) | Supabase PostgreSQL |
| Static files | `runserver` serves them | WhiteNoise from `STATIC_ROOT` after `collectstatic` |
| HTTPS | No (plain HTTP on the LAN) — Clipboard API falls back to `execCommand` | Yes (Vercel and Render) |

## Related chapters
- [10_COMPLETE_DEPLOYMENT_LIFECYCLE.md](10_COMPLETE_DEPLOYMENT_LIFECYCLE.md)
- [06_ENVIRONMENT_VARIABLES.md](06_ENVIRONMENT_VARIABLES.md)
