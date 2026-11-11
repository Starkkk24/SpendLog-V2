# 08 — Gunicorn and WhiteNoise

> **Module:** 11 Deployment & Production · **Source:** [requirements.txt](../../backend/requirements.txt), [wsgi.py](../../backend/backend/wsgi.py), [settings.py:74-84, 177-183](../../backend/backend/settings.py#L177-L183) · Both added in `9f02786` (2026-10-17)

---

## 1. Gunicorn

**Concept.** `python manage.py runserver` is a development server: single process, auto-reload, not hardened. In production you need a **WSGI server** that manages several worker processes, restarts crashed workers, and handles many connections. Gunicorn ("Green Unicorn") is the most common one for Django.

```mermaid
flowchart LR
    RP["Render's proxy<br/>(TLS termination)"] --> M["Gunicorn master<br/>(binds 0.0.0.0:$PORT)"]
    M --> W1["worker 1<br/>imports backend.wsgi"]
    M --> W2["worker 2"]
    W1 --> D["Django application"]
```

| Detail | SpendLog |
|---|---|
| Entry point | `backend/wsgi.py` → `application = get_wsgi_application()` |
| Typical command | `gunicorn backend.wsgi:application` *(not in repo)* |
| Port | Gunicorn uses the `PORT` environment variable when set (Render sets it) |
| Workers | Not configured in the repo → Gunicorn's default (1 sync worker) unless set in the start command or `WEB_CONCURRENCY` |
| Each worker | Holds its own Django instance; with `CONN_MAX_AGE = 0`, opens a DB connection per request |

> *Illustrative example — a fuller start command:* `gunicorn backend.wsgi:application --workers 2 --timeout 60 --access-logfile -`

## 2. WhiteNoise

**Concept.** Django does not serve static files (CSS, JS, images) in production. Normally a web server like Nginx would. On a platform like Render, WhiteNoise lets the Python app serve them efficiently: it reads files from `STATIC_ROOT` at startup, serves them with compression and far-future cache headers.

| Setting | Effect |
|---|---|
| `'whitenoise.middleware.WhiteNoiseMiddleware'` right after `SecurityMiddleware` | Static requests are answered before the rest of the stack runs |
| `STATIC_ROOT = BASE_DIR / "staticfiles"` | Where `collectstatic` writes files |
| `STORAGES["staticfiles"] = CompressedManifestStaticFilesStorage` | During `collectstatic`: write gzip (and Brotli if installed) versions, add content hashes to file names, and record them in a manifest so `{% static %}` emits hashed URLs |

What SpendLog serves this way: the **admin's** and **DRF browsable API's** CSS/JS. The Next.js frontend's assets are served by Vercel, not WhiteNoise.

Locally, `backend/staticfiles/` already exists from a previous `collectstatic` run (e.g. `admin/css/base.428a30193bdc.css` and `.gz` files) and is git-ignored.

## 3. What breaks without them

| Missing | Effect |
|---|---|
| Gunicorn (using `runserver` on Render) | Works but single-threaded, not for production |
| `collectstatic` step | With `DEBUG=False`, admin pages fail with "Missing staticfiles manifest entry" (500) |
| WhiteNoise middleware | Admin loads without styles (404 for `/static/…`) |

## Related chapters
- [04_RENDER_BACKEND_DEPLOYMENT.md](04_RENDER_BACKEND_DEPLOYMENT.md)
- [04_BACKEND/02_SETTINGS_AND_MIDDLEWARE.md §9](../04_BACKEND/02_SETTINGS_AND_MIDDLEWARE.md)
