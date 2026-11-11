# 06 — Environment Variables

> **Module:** 11 Deployment & Production · **Source:** [settings.py](../../backend/backend/settings.py), [lib/api.ts](../../frontend/lib/api.ts), [next.config.ts](../../frontend/next.config.ts) · **Names only — values are never documented.**

---

## 1. Why environment variables

Configuration that differs between machines (secrets, database, debug mode, URLs) is read from the environment instead of being written into code. The same commit then runs locally and in production, and secrets stay out of git.

## 2. Backend variables

| Variable | Read at | Required? | Default if unset | Production guidance |
|---|---|---|---|---|
| `SECRET_KEY` | settings.py:32 | **Yes** — startup `ValueError` if empty | `""` → crash | Long, random, unique; never the historical key |
| `DEBUG` | settings.py:34 | No | `"True"` → **debug on** | `False` |
| `ALLOWED_HOSTS` | settings.py:36 | No | `localhost,10.92.215.10,10.178.190.10,127.0.0.1,10.254.162.10,` | Comma-separated custom domains (or leave the Render hostname to the next variable) |
| `RENDER_EXTERNAL_HOSTNAME` | settings.py:42 | No (Render sets it) | none | Do not set by hand |
| `USE_SUPABASE` | settings.py:117 | No | `"False"` → SQLite | `True` |
| `DB_NAME` | settings.py:123 | When `USE_SUPABASE` | `KeyError` at startup | From Supabase |
| `DB_USER` | settings.py:124 | When `USE_SUPABASE` | `KeyError` | From Supabase |
| `DB_PASSWORD` | settings.py:125 | When `USE_SUPABASE` | `KeyError` | From Supabase — secret |
| `DB_HOST` | settings.py:126 | When `USE_SUPABASE` | `KeyError` | Pooler host |
| `DB_PORT` | settings.py:127 | No | `"6543"` | Pooler port |
| `DJANGO_SETTINGS_MODULE` | manage.py, wsgi.py | No | `backend.settings` | — |

### How they are loaded

```python
load_dotenv()                                  # settings.py:31
```

| Environment | Source |
|---|---|
| Local | `backend/.env` (found by searching upward from `settings.py`); variables already exported in the shell win |
| Render | The service's Environment settings (no `.env` file exists there) |

The root-level `SpendLog-V2/.env` contains only a `SECRET_KEY` entry and is most likely unused (python-dotenv finds `backend/.env` first — *inferred*).

## 3. Frontend variables

| Variable | Read at | When evaluated | Notes |
|---|---|---|---|
| `NEXT_PUBLIC_API_URL` | lib/api.ts:5 and :53 | **Build time** — inlined into JS | Not secret (visible in the bundle). Local: `frontend/.env.local`. Vercel: project env vars, then redeploy |
| `NODE_ENV` | next.config.ts (Serwist `disable`) | Build time | Set by Next.js: `development` for `next dev`, `production` for `next build` |

## 4. Local `.env` templates *(illustrative — no real values)*

```bash
# backend/.env  — safe local defaults
SECRET_KEY=replace-with-a-long-random-string
DEBUG=True
USE_SUPABASE=False
# DB_NAME=... DB_USER=... DB_PASSWORD=... DB_HOST=... DB_PORT=6543   (only when USE_SUPABASE=True)
```

```bash
# frontend/.env.local
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```

Generate a key with: `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`.

## 5. Failure modes

| Mistake | What you see |
|---|---|
| `SECRET_KEY` missing | `ValueError: SECRET_KEY must be set in environment variables.` at startup |
| `USE_SUPABASE=True`, a `DB_*` missing | `KeyError: 'DB_HOST'` at startup |
| `DEBUG` not set on Render | Detailed error pages with settings and tracebacks exposed to the internet |
| `SECRET_KEY` changed | Every user is logged out (all JWT signatures become invalid) |
| `NEXT_PUBLIC_API_URL` changed without redeploy | Frontend keeps calling the old URL |
| `NEXT_PUBLIC_API_URL` with a trailing slash | URLs like `https://host//contacts/` — usually tolerated, but the refresh URL becomes `…//refresh/` |

## Related chapters
- [04_BACKEND/02_SETTINGS_AND_MIDDLEWARE.md](../04_BACKEND/02_SETTINGS_AND_MIDDLEWARE.md)
- [05_AUTHENTICATION_AND_SECURITY/09_SECURITY_REVIEW.md](../05_AUTHENTICATION_AND_SECURITY/09_SECURITY_REVIEW.md)
