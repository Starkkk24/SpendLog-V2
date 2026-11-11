# 04 — The Test Database and Test Isolation

> **Module:** 12 Testing & Debugging · **Source:** [settings.py:116-140](../../backend/backend/settings.py#L116-L140), [tests.py](../../backend/accounts/tests.py)

---

## 1. What `manage.py test` does with the database

```mermaid
sequenceDiagram
    participant T as manage.py test
    participant S as settings.DATABASES
    participant DB as Database server / file
    T->>S: read the "default" database config
    alt SQLite
        T->>DB: create an IN-MEMORY database (file:memorydb_default?mode=memory)
    else PostgreSQL (USE_SUPABASE=True)
        T->>DB: CREATE DATABASE test_<DB_NAME> on the Supabase server
    end
    T->>DB: run all migrations (accounts, auth, token_blacklist, …)
    loop each test
        T->>DB: BEGIN (TestCase wraps the test)
        T->>DB: setUp() rows, test requests
        T->>DB: ROLLBACK
    end
    T->>DB: destroy the test database
```

The audit run's output ended with: `Destroying test database for alias 'default' ('file:memorydb_default?mode=memory&cache=shared')…` — an in-memory SQLite database, because the run used `USE_SUPABASE=False`.

## 2. The `USE_SUPABASE` trap

| `USE_SUPABASE` when running tests | Test database |
|---|---|
| `False` (or unset) | In memory, on your machine, destroyed afterwards — **safe and fast** |
| `True` (**the current value in `backend/.env`**) | `test_<DB_NAME>` created **on the Supabase server**. Slower (network per query), requires `CREATEDB` permission, and a crashed run can leave the test database behind or prompt you to delete an existing one |

The real data is not touched in either case (Django never runs tests against the real database name), but the second case uses the production server. Use:

```bash
USE_SUPABASE=False python manage.py test accounts
```

A more permanent safety net *(suggestion)*: in `settings.py`, force SQLite when `"test" in sys.argv`.

## 3. Isolation between tests

| Mechanism | Effect |
|---|---|
| `APITestCase` (a Django `TestCase`) | Every test runs inside a transaction that is rolled back — tests cannot see each other's rows |
| `setUp()` | Recreates the needed users/contacts before each test |
| Auto-increment ids are **not** reset by rollback on every database | Never hard-code ids; tests use `self.contact.id`. (`/contacts/999999/` is used deliberately as a non-existent id) |
| `force_authenticate(user)` | Bypasses JWT; each test chooses its user |

## 4. Fixtures vs `setUp` builders

Django supports JSON/YAML **fixtures** (`fixtures = ["data.json"]`) loaded before each test. SpendLog uses none; it builds data in Python with small helper methods (`create_transaction`, `user_paid`, `contact_paid`, `individual`, `seed_mixed`). Advantages: the data is visible next to the test, uses real model code, and expresses intent ("alice paid 25, unsettled"). Libraries like `factory_boy` generalise this pattern if the suite grows.

## 5. Timezones and dates in tests

Tests create datetimes with `timezone.now()` (aware, UTC) and spread them out with `timedelta(days=…)` (`next_datetime()` in `ContactBalanceTests`) so "newest first" ordering is deterministic. String datetimes in payloads include `Z` (`"2026-01-01T10:00:00Z"`), matching what the frontend sends.

## Related chapters
- [07_DATABASE/07_SQLITE_POSTGRESQL_AND_SUPABASE.md](../07_DATABASE/07_SQLITE_POSTGRESQL_AND_SUPABASE.md)
- [02_BACKEND_TEST_SUITE_WALKTHROUGH.md](02_BACKEND_TEST_SUITE_WALKTHROUGH.md)
