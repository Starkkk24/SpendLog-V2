# 04 — Render Backend Deployment

> **Module:** 11 Deployment & Production · **Source:** [requirements.txt](../../backend/requirements.txt), [settings.py](../../backend/backend/settings.py), [wsgi.py](../../backend/backend/wsgi.py) · **Verified:** the code expects Render (`RENDER_EXTERNAL_HOSTNAME`). **Not verifiable from repo:** build/start commands, Python version, plan, region, environment values.

---

## 1. What a Render web service needs from SpendLog

| Requirement | Provided by |
|---|---|
| Dependencies | `backend/requirements.txt` (11 pinned packages) |
| A WSGI app | `backend.wsgi:application` |
| A production server | `gunicorn==26.2.0` |
| Static files served by Python | `whitenoise==6.12.0` + `STATIC_ROOT` + `CompressedManifestStaticFilesStorage` |
| Host validation | `ALLOWED_HOSTS` env var + automatic `RENDER_EXTERNAL_HOSTNAME` |
| Database | `USE_SUPABASE=True` + `DB_*` variables |
| Secrets | `SECRET_KEY` |

## 2. Typical commands *(the usual Render setup for this code — not found in the repo; check your dashboard)*

| Setting | Typical value | Why |
|---|---|---|
| Root directory | `backend` | `manage.py` and `requirements.txt` live there |
| Build command | `pip install -r requirements.txt && python manage.py collectstatic --noinput` | Install packages; gather admin/DRF static files for WhiteNoise |
| Migrations | `python manage.py migrate` in the build, a pre-deploy command, or run manually | The database schema must match the code |
| Start command | `gunicorn backend.wsgi:application` | Gunicorn binds to Render's `$PORT` automatically via the `PORT` environment variable it reads |

> **Why it matters:** if `collectstatic` does not run, `CompressedManifestStaticFilesStorage` cannot find the manifest and the **admin** fails with errors about missing static files when `DEBUG=False`. The API itself does not need static files.

## 3. The `RENDER_EXTERNAL_HOSTNAME` trick

```python
# settings.py:41-44
# Render sets this to the service's own *.onrender.com hostname.
RENDER_EXTERNAL_HOSTNAME = os.environ.get("RENDER_EXTERNAL_HOSTNAME")
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)
```

Render injects this variable into every service. Appending it means you do not have to hard-code the service URL in `ALLOWED_HOSTS` — and a renamed service keeps working. Added in `7779a9d` ("fix: configure Render production host") on 2026-10-29.

## 4. Environment to set on Render

| Variable | Value guidance |
|---|---|
| `SECRET_KEY` | Long random string; never the historical development key |
| `DEBUG` | `False` |
| `ALLOWED_HOSTS` | Your custom domain(s), comma-separated (the Render hostname is added automatically). If you leave it unset, the local LAN defaults are used |
| `USE_SUPABASE` | `True` |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | From the Supabase dashboard's connection settings (pooler) |

Full table: [06_ENVIRONMENT_VARIABLES.md](06_ENVIRONMENT_VARIABLES.md).

## 5. Behaviour you will notice *(inferred, depends on the plan)*

| Behaviour | Effect on SpendLog |
|---|---|
| Free-tier services sleep after inactivity | First request takes much longer or fails → `lib/api.ts` keeps the session on 5xx/network refresh errors (`67599a7`) |
| Each deploy restarts workers | In-flight requests may fail; no user state is lost (stateless JWT) |
| Logs | stdout/stderr — Django's error logs, Gunicorn access logs, and the debug `print` in `individual_transaction_list` |

## 6. Python version

Locally the virtualenv runs **Python 3.14.8** (Verified (run)). Django 6.0 requires Python ≥ 3.12. The repo does not pin a version for Render (`runtime.txt`/`.python-version` absent), so Render uses its default — make sure it is ≥ 3.12.

## Related chapters
- [08_GUNICORN_AND_WHITENOISE.md](08_GUNICORN_AND_WHITENOISE.md)
- [05_SUPABASE_PRODUCTION_DATABASE.md](05_SUPABASE_PRODUCTION_DATABASE.md)
