# 07 — SQLite, PostgreSQL and Supabase

> **Module:** 07 Database · **Source:** [settings.py:116-140](../../backend/backend/settings.py#L116-L140) · Connection values are never shown; only variable names.

---

## 1. One switch, two databases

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
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
```

| `USE_SUPABASE` value | Database |
|---|---|
| unset, `False`, `false`, anything except `"true"` (any case) | SQLite file `backend/db.sqlite3` |
| `True` / `true` | PostgreSQL on Supabase via psycopg2 |

> **Watch out (S8):** the local `backend/.env` currently contains `USE_SUPABASE=True` (the value of this flag was checked during the audit; no other values were read). That means `runserver`, `migrate`, `createsuperuser`, `shell` **and `test`** on your machine all talk to the Supabase database. If that is your production database, a local experiment changes real data, and `manage.py test` creates and drops a `test_<DB_NAME>` database on that server. Override for one command with `USE_SUPABASE=False python manage.py …` — python-dotenv does not override variables already set in the shell.

## 2. What Supabase is (and is not) used for

Supabase is a hosted platform built around PostgreSQL. It also offers authentication, storage, realtime and auto-generated REST APIs. **SpendLog uses only the PostgreSQL database.** Verified (code): no Supabase client library in `package.json` or `requirements.txt`; all access goes through Django's ORM with one database user; authentication is Django + SimpleJWT.

## 3. The connection settings explained

| Setting | Purpose |
|---|---|
| `ENGINE: django.db.backends.postgresql` | Use Django's PostgreSQL backend, which uses the `psycopg2` driver (`psycopg2-binary` in requirements) |
| `NAME`, `USER`, `PASSWORD` | Database credentials, from environment variables |
| `HOST` | Supabase's database host name (for the pooler, a `*.pooler.supabase.com` style host is typical — *inferred*, not visible) |
| `PORT` default `6543` | Supabase's convention: `5432` for direct / session-mode connections, `6543` for the **transaction-mode pooler** *(inferred from Supabase's documented ports; the actual `DB_PORT` value was not inspected)* |
| `sslmode: require` | Encrypt the connection with TLS; refuse unencrypted |
| `CONN_MAX_AGE: 0` | Open a new connection for each request and close it afterwards |

History (Verified (git)): the default port changed from `5432` to `6543` in `9f8923c` ("backend optimization-01").

## 4. SQLite vs PostgreSQL — differences that matter for SpendLog

| Topic | SQLite (local) | PostgreSQL (Supabase) | Impact |
|---|---|---|---|
| Server | None — a file opened by the Django process | Separate server over the network (TLS) | Each query costs a network round trip in production |
| Decimal storage | `decimal` affinity (stored as text/real internally); Django converts | true `numeric(10,2)` | Rounding identical through Django's `Decimal` handling |
| `ALTER TABLE` | Limited → Django rebuilds tables | Full support | Migrations run differently but reach the same schema |
| Concurrency | One writer at a time (database-level lock) | Row-level locking, many writers | Irrelevant for one local user |
| Case sensitivity of `=` on text | Case-sensitive for `=` (`LIKE` is case-insensitive for ASCII) | Case-sensitive | Usernames and contact names are case-sensitive on both |
| Time zones | Stored as text; Django handles UTC | `timestamptz` | Same behaviour with `USE_TZ=True` |
| Tests | In-memory database, fast | Test database created on the server | Run tests on SQLite |

> **Why it matters:** code that works on SQLite can still behave differently on PostgreSQL (locking, very long transactions, constraint timing). For a project this size the risk is small, but a staging run against PostgreSQL before big schema changes is good practice.

## 5. How Django talks to Supabase on each request

```mermaid
sequenceDiagram
    participant G as Gunicorn worker (Render)
    participant D as Django
    participant P as Supabase pooler (port 6543)
    participant PG as PostgreSQL
    G->>D: request
    D->>P: open TCP + TLS (sslmode=require), authenticate
    P->>PG: lends a server connection
    D->>P: queries (2–7 per request)
    P->>PG: forwards
    PG-->>D: rows
    D->>P: close connection (CONN_MAX_AGE = 0)
    D-->>G: response
```

The pooler keeps the expensive server-side connections open; Django's cheap(er) client connection to the pooler is still opened and closed per request. Latency implications: [08_DATABASE_CONNECTION_AND_LATENCY.md](08_DATABASE_CONNECTION_AND_LATENCY.md).

## 6. Switching databases safely

| Goal | Command |
|---|---|
| Run locally on SQLite regardless of `.env` | `USE_SUPABASE=False python manage.py runserver` |
| Run tests safely | `USE_SUPABASE=False python manage.py test accounts` |
| Apply migrations to Supabase on purpose | `USE_SUPABASE=True python manage.py migrate` (with `DB_*` set) |
| See which database is configured | `python manage.py shell -c "from django.conf import settings; print(settings.DATABASES['default']['ENGINE'])"` |

## Related chapters
- [08_DATABASE_CONNECTION_AND_LATENCY.md](08_DATABASE_CONNECTION_AND_LATENCY.md)
- [11_DEPLOYMENT_AND_PRODUCTION/05_SUPABASE_PRODUCTION_DATABASE.md](../11_DEPLOYMENT_AND_PRODUCTION/05_SUPABASE_PRODUCTION_DATABASE.md)
- [12_TESTING_AND_DEBUGGING/04_TEST_DATABASE_AND_ISOLATION.md](../12_TESTING_AND_DEBUGGING/04_TEST_DATABASE_AND_ISOLATION.md)
