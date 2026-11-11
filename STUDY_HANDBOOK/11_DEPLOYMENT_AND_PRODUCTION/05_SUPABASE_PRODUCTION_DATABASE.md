# 05 — Supabase as the Production Database

> **Module:** 11 Deployment & Production · Configuration mechanics are in [07_DATABASE/07_SQLITE_POSTGRESQL_AND_SUPABASE.md](../07_DATABASE/07_SQLITE_POSTGRESQL_AND_SUPABASE.md); this chapter covers **operating** it. No credentials or hostnames are reproduced.

---

## 1. Role

Supabase provides the managed PostgreSQL server. SpendLog uses it **only** as a database — not Supabase Auth, Storage, Realtime or its REST API (Verified (code)).

## 2. Production operations checklist

| Task | How |
|---|---|
| Apply migrations | `USE_SUPABASE=True python manage.py migrate` from a trusted environment, or in Render's build/pre-deploy step |
| Check migration state | `python manage.py showmigrations accounts` (pointed at Supabase) |
| Create an admin user | `python manage.py createsuperuser` (pointed at Supabase), then use `/admin/` on Render |
| Back up | Supabase dashboard backups *(availability depends on the plan — not inspected)*; or `pg_dump` with the connection string |
| Clean old token rows | `python manage.py flushexpiredtokens` (SimpleJWT) — `token_blacklist_outstandingtoken` grows on every login |
| Inspect data | Supabase table editor, or Django admin |

## 3. The local `.env` currently targets Supabase

`backend/.env` has `USE_SUPABASE=True` (only this flag's value was checked during the audit). Unless the `DB_*` values there point to a separate development project, **every local command uses production data**:

| Local command | Consequence |
|---|---|
| `runserver` + using the app | Real rows created/changed |
| `migrate` after editing models | Production schema changed immediately |
| `test` | Django creates and drops `test_<DB_NAME>` on the Supabase server (needs `CREATEDB` permission; may fail or leave a database behind) |
| `shell` experiments | Real data at risk |

Safer options:

1. Keep `USE_SUPABASE=False` in the local `.env`; export `USE_SUPABASE=True` only for deliberate production commands.
2. Or create a second Supabase project for development and put *its* credentials in the local `.env`.

## 4. Things that are good to know *(general Supabase behaviour, not verified for this project)*

| Topic | Note |
|---|---|
| Free-tier projects may be paused after a period of inactivity | A paused database makes every API call fail until it is resumed in the dashboard |
| Pooler (port 6543) vs direct (5432) | SpendLog defaults to the pooler; migrations and long-running admin tasks sometimes work better on the direct/session connection |
| Row Level Security | Not relevant: SpendLog connects as one database role and enforces access in Django |
| Connection limits | Pooler protects the database from many short connections (`CONN_MAX_AGE = 0`) |

## 5. Schema change procedure

1. Change `models.py` → `makemigrations` → review the file (`sqlmigrate` to see SQL).
2. Test locally on SQLite (`USE_SUPABASE=False`).
3. Commit model + migration together.
4. Apply to Supabase (`migrate`) **before or together with** deploying the backend that uses it.
5. Deploy the frontend if the API shape changed.

## Related chapters
- [07_DATABASE/06_MIGRATIONS.md](../07_DATABASE/06_MIGRATIONS.md)
- [12_TESTING_AND_DEBUGGING/04_TEST_DATABASE_AND_ISOLATION.md](../12_TESTING_AND_DEBUGGING/04_TEST_DATABASE_AND_ISOLATION.md)
