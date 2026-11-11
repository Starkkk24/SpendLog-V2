# 02 — Django Fundamentals

> **Module:** 03 Foundation Concepts · **Read time:** 30 minutes · **Prerequisites:** [01_PYTHON_CONCEPTS_USED.md](01_PYTHON_CONCEPTS_USED.md)

Django is a Python web framework: code that turns incoming HTTP requests into responses, with batteries included for databases, users and an admin site. This chapter explains the parts SpendLog uses, at concept level. The SpendLog-specific detail is in [04_BACKEND](../04_BACKEND/01_DJANGO_PROJECT_STRUCTURE.md).

---

## 1. What Django gives SpendLog

| Django feature | Used for in SpendLog | Where |
|---|---|---|
| Settings system | All configuration from one module | `backend/backend/settings.py` |
| URL dispatcher | Path → view function | `backend/backend/urls.py` |
| ORM (models, QuerySets) | Every database read and write | `accounts/models.py`, every view |
| Migrations | Evolving the schema seven times | `accounts/migrations/` |
| `django.contrib.auth` | The `User` model, password hashing, `authenticate()` | Signup, login |
| Admin site | Browsing and editing all data at `/admin/` | `accounts/admin.py` |
| Middleware | Cross-cutting request/response processing | `MIDDLEWARE` in settings |
| Test framework | Isolated test database, test client | `accounts/tests.py` (via DRF's `APITestCase`) |
| Static files | Admin CSS/JS collected and served (with WhiteNoise) | `STATIC_ROOT` |
| `manage.py` commands | `runserver`, `migrate`, `makemigrations`, `test`, `createsuperuser`, `collectstatic` | [14_APPENDICES/03_COMMAND_REFERENCE.md](../14_APPENDICES/03_COMMAND_REFERENCE.md) |

What SpendLog does **not** use: templates for pages (all UI is Next.js), forms, sessions for the API, signals, class-based generic views, the cache framework.

## 2. Project vs app

| | **Project** | **App** |
|---|---|---|
| What | The configuration for one website | A reusable package for one area of functionality |
| SpendLog | `backend/backend/` | `backend/accounts/` |
| Contains | `settings.py`, `urls.py`, `wsgi.py`, `asgi.py` | `models.py`, `views.py`, `serializers.py`, `admin.py`, `tests.py`, `migrations/` |
| Created with | `django-admin startproject backend` | `python manage.py startapp accounts` |
| Activated by | `DJANGO_SETTINGS_MODULE=backend.settings` | Listing `'accounts'` in `INSTALLED_APPS` |

The confusing double `backend/backend/` comes from running `startproject backend` inside a folder that was also named `backend`: the outer folder holds `manage.py`, the inner one is the Python package.

## 3. The request cycle in Django terms

```mermaid
flowchart LR
    A["HTTP request"] --> B["WSGI handler<br/>(wsgi.py)"]
    B --> C["Middleware<br/>(in order)"]
    C --> D["URL resolver<br/>(urls.py)"]
    D --> E["View<br/>(views.py)"]
    E --> F["Models / ORM"]
    F --> G[("DB")]
    E --> H["Response"]
    H --> C2["Middleware<br/>(reverse order)"]
    C2 --> I["HTTP response"]
```

1. A server (Gunicorn or `runserver`) calls the WSGI `application`.
2. Each middleware may inspect or modify the request.
3. The URL resolver finds the first matching pattern and calls its view with the request and any captured parameters.
4. The view does the work — often through models.
5. The view returns a response; middleware may modify it on the way out.

## 4. Models and the ORM — the concept

A model class describes a table; a model instance is a row; a *QuerySet* is a lazy description of a query.

```python
Contact.objects.filter(owner=request.user)      # QuerySet: nothing has run yet
list(Contact.objects.filter(owner=request.user)) # iterating runs: SELECT … WHERE owner_id = 1
```

*Lazy* means Django builds the SQL but waits until you actually need rows (iterate, `len()`, `list()`, slicing, serializing). This is why `get_user_transactions()` can be built once and then narrowed with `.get(id=pk)` before it ever hits the database. Details: [04_BACKEND/08_MODELS_AND_ORM.md](../04_BACKEND/08_MODELS_AND_ORM.md).

## 5. Migrations — the concept

You edit `models.py`; `python manage.py makemigrations` writes a Python file describing the change; `python manage.py migrate` applies it to the database and records it in the `django_migrations` table. The same migration files can be applied to SQLite locally and PostgreSQL in production. Details: [07_DATABASE/06_MIGRATIONS.md](../07_DATABASE/06_MIGRATIONS.md).

## 6. The auth system — the concept

`django.contrib.auth` provides:

- `User` — `username`, `password` (stored as a salted hash, never plain text), `is_staff`, `is_superuser`, `is_active`, …
- `User.objects.create_user(username, password)` — hashes the password.
- `authenticate(username=..., password=...)` — returns the `User` if the password matches its hash, else `None`.
- `request.user` — set by an authentication mechanism; `AnonymousUser` when nobody is identified.

In SpendLog, Django's *session* login is used only by the admin site. The API identifies users with JWT through DRF. Details: [05_AUTHENTICATION_AND_SECURITY/02_DJANGO_USER_AND_ACCOUNT_SYSTEM.md](../05_AUTHENTICATION_AND_SECURITY/02_DJANGO_USER_AND_ACCOUNT_SYSTEM.md).

## 7. The admin — the concept

Registering a model gives you list, search, create, edit and delete screens for it:

```python
# backend/accounts/admin.py
@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "owner", "created_at")
    search_fields = ("name",)
```

To use it: `python manage.py createsuperuser`, then open `/admin/`. It is the fastest way to inspect real data while debugging. Note that the admin shows **all users' data** to a superuser — it is an operator tool, not part of the app.

## 8. Settings — the concept

`settings.py` is plain Python executed once at startup. Django reads uppercase names from it (`DEBUG`, `INSTALLED_APPS`, `DATABASES`, …); third-party packages read their own (`REST_FRAMEWORK`, `SIMPLE_JWT`, `CORS_ALLOWED_ORIGINS`). Because it is code, it can read environment variables and choose a database — which SpendLog does. Details: [04_BACKEND/02_SETTINGS_AND_MIDDLEWARE.md](../04_BACKEND/02_SETTINGS_AND_MIDDLEWARE.md).

## Check yourself
1. Which folder is the project and which is the app?
2. What does "QuerySets are lazy" mean, and why is it useful?
3. Where is the `User` model defined, and what does `create_user` do that `User.objects.create` would not?
4. Name two Django features SpendLog does not use, and say what replaces them.

## Related chapters
- [03_DRF_FUNDAMENTALS.md](03_DRF_FUNDAMENTALS.md)
- [04_BACKEND/01_DJANGO_PROJECT_STRUCTURE.md](../04_BACKEND/01_DJANGO_PROJECT_STRUCTURE.md)
