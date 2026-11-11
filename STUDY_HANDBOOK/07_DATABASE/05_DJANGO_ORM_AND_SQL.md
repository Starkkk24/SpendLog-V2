# 05 — Django ORM and the SQL It Produces

> **Module:** 07 Database · **Evidence:** SQL captured with `CaptureQueriesContext` while calling SpendLog's real endpoints on an in-memory SQLite database during the audit (Verified (run)). PostgreSQL SQL is equivalent, with minor syntax differences.

Seeing the SQL behind each ORM call is the fastest way to understand performance and correctness.

---

## 1. `GET /contacts/` — one simple query

```python
Contact.objects.filter(owner=request.user)
```
```sql
SELECT "accounts_contact"."id", "accounts_contact"."owner_id", "accounts_contact"."name", "accounts_contact"."created_at"
FROM "accounts_contact"
WHERE "accounts_contact"."owner_id" = 1
```

No `ORDER BY`: the database may return rows in any order; the contacts page sorts them by name.

## 2. `GET /transactions/` — `select_related` + `prefetch_related`

```python
Transaction.objects.filter(Q(payer_user=user) | Q(payer_contact__owner=user)) \
    .select_related("payer_user", "payer_contact") \
    .prefetch_related("splits__user", "splits__contact")
```

**Query 1** — the transactions, with both payers joined in:

```sql
SELECT "accounts_transaction".*,  "auth_user".*,  "accounts_contact".*          -- columns abbreviated
FROM "accounts_transaction"
LEFT OUTER JOIN "auth_user"        ON ("accounts_transaction"."payer_user_id"    = "auth_user"."id")
LEFT OUTER JOIN "accounts_contact" ON ("accounts_transaction"."payer_contact_id" = "accounts_contact"."id")
WHERE ("accounts_transaction"."payer_user_id" = 1 OR "accounts_contact"."owner_id" = 1)
```

**Queries 2–4** — the prefetches:

```sql
SELECT … FROM "accounts_transactionsplit" WHERE "accounts_transactionsplit"."transaction_id" IN (1, 2, 3, …)
SELECT … FROM "auth_user"        WHERE ("auth_user"."id") IN ((1))
SELECT … FROM "accounts_contact" WHERE ("accounts_contact"."id") IN ((4, 7, …))
```

| ORM piece | SQL effect |
|---|---|
| `Q(a) \| Q(b)` | `WHERE (a OR b)` |
| `payer_contact__owner=user` | needs the contact table → reuses the `LEFT OUTER JOIN` that `select_related("payer_contact")` added |
| `select_related` on nullable FKs | `LEFT OUTER JOIN` (so transactions with a `NULL` payer column are kept) |
| `prefetch_related("splits")` | one extra query with `IN (…all transaction ids…)`; Python then attaches each split to its transaction |
| `"splits__user"`, `"splits__contact"` | one query per relation, on the users/contacts referenced by those splits |

> **Watch out:** `select_related("payer_user")` selects **every** `auth_user` column — including the password hash — into memory. It is never sent to the client (the serializer only reads `username`), but `.only()` or `.defer()` could avoid loading it.

## 3. `GET /contacts/<pk>/balance/` — three queries

```sql
-- 1. ownership check (get_object_or_404)
SELECT … FROM "accounts_contact" WHERE ("accounts_contact"."id" = 1 AND "accounts_contact"."owner_id" = 1) LIMIT 21

-- 2. contact_splits(...).select_related("transaction")
SELECT "accounts_transactionsplit".*, "accounts_transaction".*
FROM "accounts_transactionsplit"
INNER JOIN "accounts_transaction" ON ("accounts_transactionsplit"."transaction_id" = "accounts_transaction"."id")
WHERE (("accounts_transactionsplit"."contact_id" = 1 AND "accounts_transaction"."payer_user_id" = 1)
    OR ("accounts_transaction"."payer_contact_id" = 1 AND "accounts_transactionsplit"."user_id" = 1))

-- 3. individual transactions
SELECT … FROM "accounts_individualtransaction" WHERE "accounts_individualtransaction"."contact_id" = 1
```

`LIMIT 21` comes from `.get()`: Django fetches up to 21 rows so it can raise `MultipleObjectsReturned` with a helpful count. A non-nullable FK in `select_related` uses an `INNER JOIN`.

## 4. `GET /profile/balance/` — two queries

```sql
SELECT "accounts_transactionsplit".*, "accounts_transaction".*, T5.*, "accounts_contact".*
FROM "accounts_transactionsplit"
LEFT OUTER JOIN "accounts_contact" ON ("accounts_transactionsplit"."contact_id" = "accounts_contact"."id")
INNER JOIN "accounts_transaction" ON ("accounts_transactionsplit"."transaction_id" = "accounts_transaction"."id")
LEFT OUTER JOIN "accounts_contact" T5 ON ("accounts_transaction"."payer_contact_id" = T5."id")
WHERE (("accounts_transactionsplit"."contact_id" IS NOT NULL AND "accounts_transaction"."payer_user_id" = 1)
    OR (T5."owner_id" = 1 AND "accounts_transactionsplit"."user_id" = 1))

SELECT "accounts_individualtransaction".*, "accounts_contact".*
FROM "accounts_individualtransaction"
INNER JOIN "accounts_contact" ON ("accounts_individualtransaction"."contact_id" = "accounts_contact"."id")
WHERE "accounts_contact"."owner_id" = 1
```

`T5` is a **table alias**: the contact table is joined twice (once as the split's participant, once as the transaction's payer), so the second copy needs another name.

## 5. `POST /contacts/<pk>/settle-all/` — a transaction with bulk updates

```sql
SELECT … FROM "accounts_contact" WHERE ("id" = 1 AND "owner_id" = 1) LIMIT 21
BEGIN
SELECT … splits … (as in §3)
SELECT … individual transactions …
UPDATE "accounts_transactionsplit" SET "settled_amount" = "accounts_transactionsplit"."amount"
 WHERE "accounts_transactionsplit"."id" IN (
   SELECT U0."id" FROM "accounts_transactionsplit" U0
   INNER JOIN "accounts_transaction" U2 ON (U0."transaction_id" = U2."id")
   WHERE (((U0."contact_id" = 1 AND U2."payer_user_id" = 1) OR (U2."payer_contact_id" = 1 AND U0."user_id" = 1))
          AND U0."settled_amount" < (U0."amount")))
UPDATE "accounts_individualtransaction" SET "settled_amount" = "accounts_individualtransaction"."amount"
 WHERE ("contact_id" = 1 AND "settled_amount" < ("amount"))
COMMIT
```

| ORM | SQL |
|---|---|
| `with db_transaction.atomic():` | `BEGIN` … `COMMIT` |
| `.filter(settled_amount__lt=F("amount"))` | `settled_amount < amount` (column vs column) |
| `.update(settled_amount=F("amount"))` | `SET settled_amount = amount` — computed inside the database |
| `.update()` on a query with joins | Django rewrites it as `WHERE id IN (subquery)`, because `UPDATE` cannot directly join |

## 6. Writes in `TransactionSerializer.create`

| ORM | SQL |
|---|---|
| validation of each split's `user`/`contact` id (`PrimaryKeyRelatedField`) | one `SELECT … WHERE id = ?` per participant (tests assert exactly one extra query per participant) |
| `with transaction.atomic():` | `BEGIN` / `COMMIT` (or a `SAVEPOINT` if already in a transaction) |
| `Transaction.objects.create(**validated_data)` | `INSERT INTO accounts_transaction (…) VALUES (…) RETURNING id` |
| `TransactionSplit.objects.bulk_create([...])` | one `INSERT INTO accounts_transactionsplit (…) VALUES (…), (…), (…)` |

## 7. How to see SQL yourself

| Method | How |
|---|---|
| In a test | `with CaptureQueriesContext(connection) as ctx: …` then inspect `ctx.captured_queries` (used throughout `tests.py`) |
| For one QuerySet | `print(queryset.query)` |
| In the Django shell | `from django.db import connection; connection.queries` (only populated when `DEBUG=True`) |
| For a migration | `python manage.py sqlmigrate accounts 0007` |
| Everything | add a `django.db.backends` logger at `DEBUG` level in `LOGGING` |

> **Watch out:** run these locally with `USE_SUPABASE=False` (see [12_TESTING_AND_DEBUGGING/04_TEST_DATABASE_AND_ISOLATION.md](../12_TESTING_AND_DEBUGGING/04_TEST_DATABASE_AND_ISOLATION.md)) unless you really intend to query the remote database.

## Related chapters
- [10_OPTIMIZATION_AND_PERFORMANCE/04_QUERY_OPTIMIZATION_IN_SPENDLOG.md](../10_OPTIMIZATION_AND_PERFORMANCE/04_QUERY_OPTIMIZATION_IN_SPENDLOG.md)
- [04_BACKEND/08_MODELS_AND_ORM.md](../04_BACKEND/08_MODELS_AND_ORM.md)
