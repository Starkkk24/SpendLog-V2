# 01 — Django Project Structure

> **Module:** 04 Backend · **Source files:** `backend/manage.py`, `backend/backend/*`, `backend/accounts/*` · **Prerequisites:** [03_FOUNDATION_CONCEPTS/02_DJANGO_FUNDAMENTALS.md](../03_FOUNDATION_CONCEPTS/02_DJANGO_FUNDAMENTALS.md)

---

## 1. Backend file tree

```text
backend/
├── manage.py               ← command-line entry point
├── requirements.txt        ← Python dependencies (pinned)
├── backend/                ← PROJECT package (configuration)
│   ├── __init__.py
│   ├── settings.py         ← all configuration
│   ├── urls.py             ← all routes
│   ├── wsgi.py             ← production entry point (Gunicorn)
│   └── asgi.py             ← async entry point (unused)
└── accounts/               ← the only APP (all features)
    ├── __init__.py
    ├── apps.py             ← app configuration
    ├── models.py           ← database tables
    ├── serializers.py      ← JSON ⇄ Python, validation
    ├── views.py            ← request handlers
    ├── admin.py            ← admin screens
    ├── tests.py            ← 42 tests
    └── migrations/         ← schema history 0001–0007
```

## 2. Each file and its role

### `manage.py`
```python
# backend/manage.py
def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError("Couldn't import Django. Are you sure it's installed ...") from exc
    execute_from_command_line(sys.argv)
```

| Line | Meaning |
|---|---|
| `os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')` | Tell Django which settings module to load — unless the variable is already set. `backend.settings` means "the `settings.py` inside the `backend` package". |
| `from django.core.management import …` inside `try` | If Django is not installed (virtualenv not activated), give a friendly error instead of a raw traceback. |
| `execute_from_command_line(sys.argv)` | Run the command you typed: `python manage.py migrate` → `sys.argv == ["manage.py", "migrate"]`. |

### `backend/settings.py`
All configuration. Walked through line by line in [02_SETTINGS_AND_MIDDLEWARE.md](02_SETTINGS_AND_MIDDLEWARE.md).

### `backend/urls.py`
The one URL table for the whole site. See [03_URLS_AND_ROUTING.md](03_URLS_AND_ROUTING.md).

### `backend/wsgi.py`
```python
import os
from django.core.wsgi import get_wsgi_application
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
application = get_wsgi_application()
```
**WSGI** (Web Server Gateway Interface) is the standard contract between Python web apps and web servers. `application` is a callable the server invokes once per request. In production, a command like `gunicorn backend.wsgi:application` (the exact Render start command is **not in the repo**) imports this module and serves `application`.

### `backend/asgi.py`
The same for **ASGI**, the async successor of WSGI. Created by `startproject`, not used by SpendLog (no WebSockets, no async views).

### `accounts/apps.py`
```python
class AccountsConfig(AppConfig):
    name = 'accounts'
```
Identifies the app. Django finds it because `'accounts'` is in `INSTALLED_APPS`.

### `accounts/models.py`, `serializers.py`, `views.py`
The three layers of the API: [08_MODELS_AND_ORM.md](08_MODELS_AND_ORM.md), [06_SERIALIZERS.md](06_SERIALIZERS.md), [04_FUNCTION_BASED_VIEWS.md](04_FUNCTION_BASED_VIEWS.md) and [05_CLASS_BASED_VIEWS_AND_APIVIEW.md](05_CLASS_BASED_VIEWS_AND_APIVIEW.md).

### `accounts/admin.py`
```python
@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "owner", "created_at")
    search_fields = ("name",)

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("id", "payer_user", "payer_contact", "total_amount", "transaction_datetime")
    list_filter = ("transaction_datetime",)

@admin.register(TransactionSplit)
class TransactionSplitAdmin(admin.ModelAdmin):
    list_display = ("id", "transaction", "contact", "amount")

@admin.register(IndividualTransaction)
class TIndividualTransactionAdmin(admin.ModelAdmin):
    list_display = ("id", "direction", "amount", "settled_amount", "note", "transaction_datetime", "created_at")
```

| Piece | Meaning |
|---|---|
| `@admin.register(Model)` | Decorator that registers the class below as the admin screen for `Model` |
| `list_display` | Columns in the list view. A foreign key column (`owner`, `transaction`) shows the related object's `__str__` |
| `search_fields` | Adds a search box over these fields |
| `list_filter` | Adds a sidebar filter |

Small gaps worth knowing: `TransactionSplitAdmin` does not show `user` or `settled_amount`, and `TIndividualTransactionAdmin` does not show `contact` — so in the admin you cannot tell whose entry it is without opening it.

> **Watch out:** each `list_display` foreign-key column triggers a query per row unless `list_select_related` is set — the admin has its own N+1 problem. Fine at SpendLog's data size.

### `accounts/tests.py`
42 tests in 6 classes. See [12_TESTING_AND_DEBUGGING/02_BACKEND_TEST_SUITE_WALKTHROUGH.md](../12_TESTING_AND_DEBUGGING/02_BACKEND_TEST_SUITE_WALKTHROUGH.md).

### `accounts/migrations/`
Schema history. See [07_DATABASE/06_MIGRATIONS.md](../07_DATABASE/06_MIGRATIONS.md).

## 3. Installed apps, one by one

```python
# backend/backend/settings.py:54-66
INSTALLED_APPS = [
    'django.contrib.admin',          # the /admin/ site
    'django.contrib.auth',           # User model, password hashing, authenticate()
    'django.contrib.contenttypes',   # model registry used by admin and auth permissions
    'django.contrib.sessions',       # session storage — used by the admin login only
    'django.contrib.messages',       # one-time messages in the admin UI
    'django.contrib.staticfiles',    # collectstatic and static file finders
    'rest_framework',                # DRF: views, serializers, browsable API templates
    'rest_framework_simplejwt',      # JWT classes (templates/translations)
    'accounts',                      # SpendLog's own app
    'rest_framework_simplejwt.token_blacklist',  # OutstandingToken / BlacklistedToken tables
    'corsheaders',                   # CORS middleware support
]
```

Listing an app does three things: Django loads its models (so migrations create its tables), finds its templates and static files, and runs its startup code. `token_blacklist` is the reason `python manage.py migrate` creates the `token_blacklist_outstandingtoken` and `token_blacklist_blacklistedtoken` tables (13 migrations of its own, visible when tests set up their database).

## 4. What happens when Django starts

```mermaid
sequenceDiagram
    participant CLI as python manage.py runserver<br/>or gunicorn backend.wsgi
    participant ENV as DJANGO_SETTINGS_MODULE
    participant S as settings.py
    participant R as App registry
    participant U as urls.py
    CLI->>ENV: setdefault("backend.settings")
    CLI->>S: import settings
    S->>S: load_dotenv() reads backend/.env
    S->>S: read SECRET_KEY, DEBUG, ALLOWED_HOSTS, USE_SUPABASE…
    S-->>CLI: ValueError if SECRET_KEY empty
    CLI->>R: django.setup(): import each INSTALLED_APP and its models
    CLI->>U: (first request) import ROOT_URLCONF = 'backend.urls'
    U->>U: import accounts.views (→ serializers → models)
```

**What to notice:** settings are executed as code at startup, so a missing `SECRET_KEY` or a missing `DB_NAME` (when `USE_SUPABASE=True`, `os.environ["DB_NAME"]` raises `KeyError`) stops the process before any request is served. That is a deliberate fail-fast design.

## 5. Why everything is in one app

SpendLog began as an authentication app (Phase 1). Contacts and transactions were added to it rather than to new apps. At ~2,900 backend lines this is still easy to navigate. If it grows, a split along these lines would be natural *(suggestion)*:

| App | Would contain |
|---|---|
| `accounts` | `LoginAPI`, `SignupAPI`, `LogoutAPI`, `protected_view`, `SignupSerializer` |
| `ledger` (new) | Contact, Transaction, TransactionSplit, IndividualTransaction and their views, with its own `urls.py` mounted via `include("ledger.urls")` |

## Check yourself
1. What happens if you run `python manage.py runserver` without activating the virtualenv?
2. Which file does Gunicorn import, and what object does it look for?
3. Why does `migrate` create `token_blacklist_*` tables?
4. What would happen at startup if `USE_SUPABASE=True` but `DB_HOST` were missing?

## Related chapters
- [02_SETTINGS_AND_MIDDLEWARE.md](02_SETTINGS_AND_MIDDLEWARE.md)
- [02_SYSTEM_ARCHITECTURE/04_BACKEND_ARCHITECTURE.md](../02_SYSTEM_ARCHITECTURE/04_BACKEND_ARCHITECTURE.md)
