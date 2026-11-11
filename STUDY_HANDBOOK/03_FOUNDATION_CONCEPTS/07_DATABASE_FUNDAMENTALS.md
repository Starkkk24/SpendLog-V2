# 07 — Database Fundamentals

> **Module:** 03 Foundation Concepts · **Read time:** 25 minutes · **Prerequisites:** none

The vocabulary you need before reading [07_DATABASE](../07_DATABASE/01_DATABASE_FILE_AND_SCHEMA_MAP.md), illustrated with SpendLog's tables.

---

## 1. Database and DBMS

A **database** is an organised, persistent store of data. A **DBMS** (database management system) is the software that stores it and answers queries. SpendLog uses two DBMSs:

| DBMS | Where | Why |
|---|---|---|
| SQLite | `backend/db.sqlite3` — a single file | Zero setup for local development |
| PostgreSQL | Hosted by Supabase | A full server for production: concurrency, durability, backups |

Django's ORM hides most differences, so the same code runs on both.

## 2. Relational model: tables, rows, columns

A **relational** database stores data in **tables**. Each **row** (record) is one thing; each **column** (field) is one property.

`accounts_contact` might contain:

| id | owner_id | name | created_at |
|---|---|---|---|
| 1 | 1 | alice | 2026-10-01 10:00:00+00 |
| 2 | 1 | bob | 2026-10-01 10:05:00+00 |
| 3 | 2 | alice | 2026-10-02 09:00:00+00 |

Two contacts are called "alice" — allowed, because they belong to different users (`owner_id` 1 and 2).

## 3. Keys

| Key | Definition | SpendLog |
|---|---|---|
| **Primary key (PK)** | A column whose value uniquely identifies each row | `id` on every table (Django's auto-incrementing `BigAutoField`) |
| **Foreign key (FK)** | A column holding another table's primary key, linking the rows | `accounts_contact.owner_id` → `auth_user.id` |

## 4. Relationships

| Kind | Meaning | SpendLog |
|---|---|---|
| One-to-many | One row relates to many rows elsewhere | One user → many contacts; one transaction → many splits |
| Many-to-many | Many on both sides (usually via a join table) | Transactions ↔ contacts, *through* `TransactionSplit` (which also carries `amount` and `settled_amount`) |
| One-to-one | Exactly one each way | Not used |

`TransactionSplit` is a classic **join table with extra data**: each row links one transaction to one participant and records that participant's share.

## 5. Constraints

Rules the database itself enforces, regardless of application bugs:

| Constraint | SpendLog example | Effect |
|---|---|---|
| `NOT NULL` | `total_amount` | Value required |
| `UNIQUE` | `unique_contact_per_owner (owner, name)` | Same user cannot have two contacts with the same name |
| `FOREIGN KEY` | `split.transaction_id` | Must point at an existing transaction |
| On-delete behaviour | `PROTECT` vs `CASCADE` (Django emulates these) | Block a delete, or delete children too |
| `CHECK` | Not used | Could enforce "exactly one payer" in the DB |

## 6. Indexes

An **index** is a lookup structure (like a book index) that makes searching a column fast at the cost of extra storage and slower writes. Databases automatically index primary keys and unique constraints; Django also creates an index for each foreign key. SpendLog defines no extra indexes. Its common filters (`owner_id`, `transaction_id`, `contact_id`, `payer_user_id`, `payer_contact_id`) are all foreign keys, so they are already indexed.

## 7. SQL

SQL is the language for querying relational databases. You rarely write it in SpendLog, but the ORM generates it. This is real SQL Django produced for `GET /contacts/` during the audit:

```sql
SELECT "accounts_contact"."id", "accounts_contact"."owner_id", "accounts_contact"."name", "accounts_contact"."created_at"
FROM "accounts_contact"
WHERE "accounts_contact"."owner_id" = 1
```

| SQL keyword | Meaning |
|---|---|
| `SELECT` | Which columns |
| `FROM` | Which table |
| `WHERE` | Which rows |
| `JOIN` | Combine rows from related tables (used by `select_related`) |
| `IN (…)` | Match any of a list (used by `prefetch_related`) |
| `INSERT` / `UPDATE` / `DELETE` | Write operations |

## 8. ORM

An **Object-Relational Mapper** lets you write Python instead of SQL:

| Python (Django ORM) | SQL it produces |
|---|---|
| `Contact.objects.filter(owner=user)` | `SELECT … FROM accounts_contact WHERE owner_id = 1` |
| `Contact.objects.create(owner=user, name="alice")` | `INSERT INTO accounts_contact (owner_id, name, created_at) VALUES (1, 'alice', now)` |
| `contact.delete()` | `DELETE FROM accounts_contact WHERE id = 4` |
| `.filter(settled_amount__lt=F("amount")).update(settled_amount=F("amount"))` | `UPDATE … SET settled_amount = amount WHERE settled_amount < amount` |

Benefits: database independence, protection from SQL injection (values are passed as parameters), Python objects instead of tuples. Cost: it is easy to accidentally run many small queries (the N+1 problem — [10_OPTIMIZATION_AND_PERFORMANCE/02_N_PLUS_ONE_QUERY_PROBLEM.md](../10_OPTIMIZATION_AND_PERFORMANCE/02_N_PLUS_ONE_QUERY_PROBLEM.md)).

## 9. Migrations

A **migration** is a versioned description of a schema change, applied in order. Like git commits for your table structure. SpendLog has seven; see [07_DATABASE/06_MIGRATIONS.md](../07_DATABASE/06_MIGRATIONS.md).

## 10. Transactions (the database kind)

A **database transaction** groups operations so they all succeed (COMMIT) or all fail (ROLLBACK). This is the "A" (atomicity) in ACID.

> Two different "transactions" exist in SpendLog. The `Transaction` **model** is a money event. `transaction.atomic()` is a **database transaction**. The code even renames the import to `db_transaction` in `views.py` to keep them apart.

Captured during the audit — `POST /contacts/4/settle-all/` produces `BEGIN`, two `SELECT`s, two `UPDATE`s, `COMMIT`. If the second `UPDATE` failed, the first would be rolled back.

## 11. Connections and pooling

Opening a database connection costs time (TCP handshake, TLS handshake for Supabase, authentication). A **connection pool** keeps connections open and lends them out. Django can reuse one connection per worker across requests with `CONN_MAX_AGE`; SpendLog sets it to `0` (a new connection per request) and connects to Supabase's pooler port `6543`. Trade-offs in [07_DATABASE/08_DATABASE_CONNECTION_AND_LATENCY.md](../07_DATABASE/08_DATABASE_CONNECTION_AND_LATENCY.md).

## Check yourself
1. Why can two contacts both be named "alice"?
2. Which SpendLog table is a join table with extra data, and between which tables?
3. What is the difference between the `Transaction` model and a database transaction?
4. Which columns that SpendLog filters on are already indexed, and why?

## Related chapters
- [07_DATABASE/02_SPENDLOG_ER_DIAGRAM.md](../07_DATABASE/02_SPENDLOG_ER_DIAGRAM.md)
- [07_DATABASE/05_DJANGO_ORM_AND_SQL.md](../07_DATABASE/05_DJANGO_ORM_AND_SQL.md)
