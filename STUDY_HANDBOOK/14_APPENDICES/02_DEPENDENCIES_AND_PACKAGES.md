# Appendix 02 — Dependencies and Packages

> Sources: [backend/requirements.txt](../../backend/requirements.txt), [frontend/package.json](../../frontend/package.json). Versions as of commit `8e648b9`.

---

## Backend (`requirements.txt`, all pinned)

| Package | Version | What SpendLog uses it for | Where |
|---|---|---|---|
| `Django` | 6.0.4 | Framework: ORM, migrations, auth, admin, settings, URL routing | everywhere |
| `asgiref` | 3.11.1 | Django dependency (sync/async adapters) | indirect |
| `sqlparse` | 0.5.5 | Django dependency (SQL formatting for `sqlmigrate`, debug output) | indirect |
| `djangorestframework` | 3.17.1 | API views, serializers, `Response`, permissions | views.py, serializers.py |
| `djangorestframework_simplejwt` | 5.5.1 | `RefreshToken`, `JWTAuthentication`, `TokenRefreshView`, `token_blacklist` app | views.py, urls.py, settings.py |
| `PyJWT` | 2.12.1 | JWT encoding/signing used by SimpleJWT | indirect |
| `django-cors-headers` | 4.9.0 | `CorsMiddleware`, `CORS_ALLOWED_ORIGINS` | settings.py |
| `psycopg2-binary` | 2.9.12 | PostgreSQL driver for Supabase | settings.py (ENGINE) |
| `python-dotenv` | 1.2.2 | `load_dotenv()` reads `backend/.env` | settings.py |
| `gunicorn` | 26.2.0 | Production WSGI server on Render | start command (not in repo) |
| `whitenoise` | 6.12.0 | Static files in production | settings.py |

Not present: testing extras (`pytest`, `factory_boy`), debugging tools (`django-debug-toolbar`), API schema (`drf-spectacular`), throttling beyond DRF built-ins.

## Frontend — `dependencies`

| Package | Version range | Use | Where |
|---|---|---|---|
| `next` | 16.2.4 | Framework, routing, build | everywhere |
| `react`, `react-dom` | 19.2.4 | UI; `createPortal`; `ViewTransition` (canary types) | everywhere |
| `axios` | ^1.18.1 | HTTP client + interceptors | lib/api.ts, services, `axios.isAxiosError` in pages |
| `@tanstack/react-query` | ^5.105.0 | Server-state cache | providers.tsx, pages, modals |
| `@tanstack/react-query-devtools` | ^5.105.0 | Cache inspector (dev) | providers.tsx |
| `@serwist/next` | ^9.5.13 | Next.js integration: builds and registers the service worker | next.config.ts |
| `lucide-react` | ^1.49.0 | Icons | components, pages |
| `cmdk` | ^1.1.1 | Command-menu components — **imported but unused** | CreateTransactionModal.tsx |

## Frontend — `devDependencies`

| Package | Use |
|---|---|
| `typescript` ^5, `@types/node`, `@types/react`, `@types/react-dom` | Type checking |
| `@types/serviceworker` | Types for `app/sw.ts` (`ServiceWorkerGlobalScope`) |
| `serwist` ^9.5.13 | Service worker runtime (`Serwist` class used in `app/sw.ts`) |
| `tailwindcss` ^4.3.3, `@tailwindcss/postcss` ^4 | Styling |
| `eslint` ^9, `eslint-config-next` 16.2.4 | Linting |

## Scripts

| Script | Command | Note |
|---|---|---|
| `dev` | `next dev --webpack` | Webpack instead of Turbopack (Serwist) |
| `build` | `next build --webpack` | Generates `public/sw.js` |
| `start` | `next start` | Serve a production build locally |
| `lint` | `eslint` | Also lints `public/sw.js` (noise) |

## Keeping dependencies healthy *(suggestions)*

- `pip list --outdated`, `npm outdated` monthly; `pip-audit` and `npm audit` for vulnerabilities.
- Pin a Node version (`"engines"` in `package.json`) and a Python version for Render.
- Remove `cmdk` if it stays unused.
