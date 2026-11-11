# 02 — Settings and Middleware

> **Module:** 04 Backend · **Source file:** [backend/backend/settings.py](../../backend/backend/settings.py) (183 lines)

A walk through every block of `settings.py`, then the middleware chain.

---

## 1. Imports and token lifetimes (lines 13–21)

```python
from pathlib import Path
from dotenv import load_dotenv
import os
from datetime import timedelta

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=10),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
}
```

`SIMPLE_JWT` is read by SimpleJWT. Only two options are set; everything else uses SimpleJWT's defaults, notably:

| Option | Default value | Consequence in SpendLog |
|---|---|---|
| `ROTATE_REFRESH_TOKENS` | `False` | `/refresh/` returns only a new `access`. (`lib/api.ts` would also store a new `refresh` if one came back.) |
| `BLACKLIST_AFTER_ROTATION` | `False` | Irrelevant without rotation |
| `ALGORITHM` | `"HS256"` | Tokens are signed with HMAC-SHA256 using `SIGNING_KEY` |
| `SIGNING_KEY` | `settings.SECRET_KEY` | Changing `SECRET_KEY` invalidates every issued token |
| `AUTH_HEADER_TYPES` | `("Bearer",)` | Header must be `Authorization: Bearer <token>` |
| `USER_ID_CLAIM` | `"user_id"` | The payload stores the user's id under `user_id` |

> **Why it matters:** without rotation the refresh token is never renewed, so even someone who uses SpendLog every day must log in again **7 days after their last login**. (Verified: the installed SimpleJWT reports `ROTATE_REFRESH_TOKENS=False`, `ALGORITHM="HS256"`, `SIGNING_KEY == SECRET_KEY`, `UPDATE_LAST_LOGIN=False`.)

## 2. Paths and secrets (lines 23–51)

```python
BASE_DIR = Path(__file__).resolve().parent.parent      # → backend/
load_dotenv()
SECRET_KEY = os.environ.get("SECRET_KEY", "")
DEBUG = os.environ.get("DEBUG", "True").lower() == "true"
ALLOWED_HOSTS = os.environ.get(
    "ALLOWED_HOSTS",
    "localhost,10.92.215.10,10.178.190.10,127.0.0.1,10.254.162.10,",
).split(",")

RENDER_EXTERNAL_HOSTNAME = os.environ.get("RENDER_EXTERNAL_HOSTNAME")
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

if not SECRET_KEY:
    raise ValueError("SECRET_KEY must be set in environment variables.")
if not DEBUG and SECRET_KEY == "django-insecure-change-me":
    raise ValueError("Set a secure SECRET_KEY for production.")
```

| Line | What it does | Notes |
|---|---|---|
| `Path(__file__).resolve().parent.parent` | `settings.py` → `backend/backend/` → `backend/` | Used for `db.sqlite3` and `staticfiles` paths |
| `load_dotenv()` | Loads `KEY=value` lines from the nearest `.env` into `os.environ`, **without overriding** variables already set | On Render there is no `.env`; the dashboard sets variables |
| `SECRET_KEY` | Signs JWTs and Django's cryptographic data | Must be secret and long |
| `DEBUG` | `True` unless the variable is the text `"false"` (any case) | **Defaults to True** — production must set `DEBUG=False` (finding F11) |
| `ALLOWED_HOSTS` | Host names Django will answer to | Default contains LAN IPs from phone testing; the trailing comma adds an empty string `""` to the list, which is harmless |
| `RENDER_EXTERNAL_HOSTNAME` | Render sets this to the service's `*.onrender.com` name | Added in `7779a9d` so you do not have to hard-code it |
| Startup checks | Fail fast if the key is missing, or is the literal placeholder in production | Cannot detect a leaked old key |

## 3. Installed apps and DRF config (lines 54–72)

`INSTALLED_APPS` is explained app by app in [01_DJANGO_PROJECT_STRUCTURE.md §3](01_DJANGO_PROJECT_STRUCTURE.md). The DRF block:

```python
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    )
}
```

| Setting | Value | Effect |
|---|---|---|
| `DEFAULT_AUTHENTICATION_CLASSES` | JWT only | `SessionAuthentication` is not included, so the browsable API cannot use your admin login, and **CSRF checks never apply to the API** |
| `DEFAULT_PERMISSION_CLASSES` | not set → `AllowAny` | Each protected view must declare `IsAuthenticated` itself |
| `DEFAULT_RENDERER_CLASSES` | not set → JSON + browsable API | Opening an endpoint in a browser shows the HTML browsable API |
| Pagination, throttling | not set | Every list returns all rows; no rate limiting on `/login/` |

## 4. Middleware (lines 74–84)

```python
MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]
```

**Concept.** Middleware is a stack of functions every request passes through on the way in (top to bottom) and every response passes through on the way out (bottom to top). Each layer can modify the request, short-circuit with its own response, or modify the response.

```mermaid
flowchart TB
    IN(["request"]) --> C["CorsMiddleware"] --> S["SecurityMiddleware"] --> W["WhiteNoiseMiddleware"] --> SE["SessionMiddleware"] --> CO["CommonMiddleware"] --> CS["CsrfViewMiddleware"] --> A["AuthenticationMiddleware"] --> M["MessageMiddleware"] --> X["XFrameOptionsMiddleware"] --> V["URL resolver → view"]
    V --> OUT(["response travels back up the same stack"])
```

| # | Middleware | Job in SpendLog | Why its position matters |
|---|---|---|---|
| 1 | `CorsMiddleware` | Answers `OPTIONS` preflights and adds `Access-Control-Allow-Origin` for origins in `CORS_ALLOWED_ORIGINS` | django-cors-headers requires it "as high as possible", before anything that can return a response (otherwise error responses lack CORS headers and the browser hides them) |
| 2 | `SecurityMiddleware` | Adds headers such as `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Cross-Origin-Opener-Policy`; HTTPS redirect and HSTS are **off** (not configured) | — |
| 3 | `WhiteNoiseMiddleware` | Serves files under `/static/` (the admin's CSS/JS) straight from `STATIC_ROOT` | WhiteNoise's docs place it directly after `SecurityMiddleware` so static requests skip everything else |
| 4 | `SessionMiddleware` | Cookie sessions — used only by the admin login | Must come before `AuthenticationMiddleware` |
| 5 | `CommonMiddleware` | Validates the `Host` header against `ALLOWED_HOSTS` (400 if not allowed); `APPEND_SLASH` redirects | — |
| 6 | `CsrfViewMiddleware` | CSRF protection for the admin's forms. DRF views are marked CSRF-exempt and only re-check CSRF inside `SessionAuthentication`, which SpendLog does not use | — |
| 7 | `AuthenticationMiddleware` | Sets `request.user` from the **session** (admin). For API views DRF replaces it with the JWT user | After sessions |
| 8 | `MessageMiddleware` | Admin flash messages | — |
| 9 | `XFrameOptionsMiddleware` | `X-Frame-Options: DENY` — the site cannot be embedded in an iframe (clickjacking defence) | — |

There is **no custom middleware** in SpendLog — no request timing, no logging middleware. See [10_OPTIMIZATION_AND_PERFORMANCE/07_MEASURING_QUERIES_AND_TIMING.md](../10_OPTIMIZATION_AND_PERFORMANCE/07_MEASURING_QUERIES_AND_TIMING.md) for how you could add one.

## 5. CORS (lines 86–91)

```python
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://10.92.215.10:3000",          # a LAN address for phone testing
    "https://spendlog-v2.vercel.app",    # production frontend
]
```

An origin must match exactly (scheme + host + port, no trailing slash). Vercel *preview* deployments get different URLs and are therefore **not** allowed. Details: [11_DEPLOYMENT_AND_PRODUCTION/07_CORS_ALLOWED_HOSTS_AND_CSRF.md](../11_DEPLOYMENT_AND_PRODUCTION/07_CORS_ALLOWED_HOSTS_AND_CSRF.md).

## 6. URLs, templates, WSGI (lines 93–110)

| Setting | Value | Meaning |
|---|---|---|
| `ROOT_URLCONF` | `'backend.urls'` | Where the URL table lives |
| `TEMPLATES` | Django defaults with `APP_DIRS: True` | Needed by the admin and DRF's browsable API; SpendLog has no templates of its own |
| `WSGI_APPLICATION` | `'backend.wsgi.application'` | Used by `runserver` |

## 7. Database (lines 116–140)

```python
USE_SUPABASE = os.environ.get("USE_SUPABASE", "False").lower() == "true"

if USE_SUPABASE:
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ["DB_NAME"],
        "USER": os.environ["DB_USER"],
        "PASSWORD": os.environ["DB_PASSWORD"],
        "HOST": os.environ["DB_HOST"],
        "PORT": os.environ.get("DB_PORT", "6543"),
        "OPTIONS": {"sslmode": "require"},
        "CONN_MAX_AGE": 0,
    }}
else:
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }}
```

| Detail | Meaning |
|---|---|
| `os.environ["DB_NAME"]` (square brackets) | Required: a `KeyError` at startup if missing |
| `os.environ.get("DB_PORT", "6543")` | Optional, defaults to Supabase's pooler port *(port meaning inferred from Supabase conventions)* |
| `sslmode: require` | Encrypt the connection; refuse to connect without TLS |
| `CONN_MAX_AGE: 0` | Close the connection at the end of every request |

Explained further in [07_DATABASE/07_SQLITE_POSTGRESQL_AND_SUPABASE.md](../07_DATABASE/07_SQLITE_POSTGRESQL_AND_SUPABASE.md) and [07_DATABASE/08_DATABASE_CONNECTION_AND_LATENCY.md](../07_DATABASE/08_DATABASE_CONNECTION_AND_LATENCY.md).

## 8. Passwords, i18n, time (lines 146–171)

| Setting | Value | Note |
|---|---|---|
| `AUTH_PASSWORD_VALIDATORS` | similarity, minimum length (8), common passwords, numeric-only | **Only used when something calls `validate_password()`**. `SignupSerializer` does not, so signup accepts `"1"` (Verified (run), finding F5). They do apply to `createsuperuser` and the admin's password forms. |
| `TIME_ZONE` | `'UTC'` | Server time zone |
| `USE_TZ` | `True` | All datetimes are timezone-aware and stored in UTC. A datetime without an offset is interpreted in `TIME_ZONE` (UTC) — the reason for the frontend's `toApiDateTime` fix |
| `LANGUAGE_CODE`, `USE_I18N` | `'en-us'`, `True` | Defaults |

## 9. Static files (lines 177–183)

```python
STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}
```

`collectstatic` copies every app's static files (mainly the admin's and DRF's) into `backend/staticfiles/`, compresses them (`.gz` files appear next to the originals) and adds content hashes to the names (`base.428a30193bdc.css`) so browsers can cache them forever. WhiteNoise serves them. See [11_DEPLOYMENT_AND_PRODUCTION/08_GUNICORN_AND_WHITENOISE.md](../11_DEPLOYMENT_AND_PRODUCTION/08_GUNICORN_AND_WHITENOISE.md).

> **Watch out:** setting `STORAGES` replaces Django's default dictionary. SpendLog defines only `"staticfiles"`, so the `"default"` storage (for uploaded media) does not exist — Verified (run): `storages["default"]` raises `InvalidStorageError: Could not find config for 'default' in settings.STORAGES`. Nothing in SpendLog uploads files, so this is harmless today; if you ever add a `FileField`, add a `"default"` entry first.

## 10. What is *not* configured

| Missing setting | Effect today | Production recommendation |
|---|---|---|
| `SECURE_PROXY_SSL_HEADER` | Behind Render's proxy, Django does not know requests were HTTPS | `("HTTP_X_FORWARDED_PROTO", "https")` |
| `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS` | No forced HTTPS at the Django level (Render terminates TLS) | Consider enabling |
| `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE` | Admin cookies could be sent over HTTP | `True` in production |
| `CSRF_TRUSTED_ORIGINS` | Not needed for the API; may matter for the admin behind a proxy | Add the Render URL if admin login fails with a CSRF error |
| `LOGGING` | Django's default logging (errors to the console when `DEBUG=False`) | Fine on Render, which captures stdout/stderr |
| `DEFAULT_AUTO_FIELD` | Django 6 default is `BigAutoField` (the migrations show `BigAutoField`) | — |

Running `python manage.py check --deploy` lists these automatically.

## Related chapters
- [11_DEPLOYMENT_AND_PRODUCTION/06_ENVIRONMENT_VARIABLES.md](../11_DEPLOYMENT_AND_PRODUCTION/06_ENVIRONMENT_VARIABLES.md)
- [05_AUTHENTICATION_AND_SECURITY/09_SECURITY_REVIEW.md](../05_AUTHENTICATION_AND_SECURITY/09_SECURITY_REVIEW.md)
