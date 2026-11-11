# 05 — Database Questions

> **Module:** 13 Interview Preparation

---

### Beginner

**Q1. Describe SpendLog's tables and relationships.**
`auth_user` 1→N `accounts_contact` (owner). A transaction has one payer — `payer_user` or `payer_contact` — and 1→N splits. Each split has one participant — `user` or `contact` — plus `amount` and `settled_amount`. `accounts_individualtransaction` belongs to a contact and has a `direction` (lend/borrow). [ER diagram](../07_DATABASE/02_SPENDLOG_ER_DIAGRAM.md)

**Q2. What is a foreign key? Give one from SpendLog.**
A column that references another table's primary key; `accounts_transactionsplit.transaction_id` → `accounts_transaction.id`.

**Q3. Why `DecimalField` for money?**
Floats cannot represent most decimal fractions exactly (0.1 + 0.2 ≠ 0.3). `Decimal` stores exact base-10 values, so "splits sum to total" can be an exact comparison.

**Q4. What is a migration?**
A versioned file describing a schema change; `makemigrations` writes it, `migrate` applies it. SpendLog has seven.

### Intermediate

**Q5. What does `on_delete=PROTECT` vs `CASCADE` do in SpendLog?**
`CASCADE` on `split.transaction`: deleting a transaction deletes its splits. `PROTECT` everywhere else: you cannot delete a contact or user that is still referenced — Django raises `ProtectedError`.

**Q6. How do two unique constraints on `(transaction, user)` and `(transaction, contact)` coexist with nullable columns?**
`NULL` is not equal to `NULL` in unique constraints, so many contact splits (with `user_id NULL`) in one transaction do not collide; each real participant can still appear only once.

**Q7. Explain migration `0006`.**
Settlement v1 used a boolean. `0006` adds `settled_amount` (default 0), runs a `RunPython` that sets it to `amount` for settled splits, then drops the boolean — expand, migrate data, contract. It uses `apps.get_model` to get the historical model. Its reverse is a no-op, so rolling back would lose settlement state.

**Q8. What SQL does `select_related` produce vs `prefetch_related`?**
`select_related` → `LEFT OUTER JOIN` (nullable FK) or `INNER JOIN` in the same query. `prefetch_related` → a second `SELECT … WHERE transaction_id IN (…)` per relation. [Captured SQL](../07_DATABASE/05_DJANGO_ORM_AND_SQL.md)

**Q9. How do SQLite and PostgreSQL differ for this project?**
SQLite is an in-process file (no network, one writer, limited `ALTER TABLE` — Django rebuilds tables); PostgreSQL on Supabase is a network server with full DDL and concurrency. The ORM hides most differences; one setting (`USE_SUPABASE`) switches between them.

### Advanced

**Q10. Is the "user or contact" design (exclusive arc) a good idea?**
Pros: real foreign keys with integrity, simple joins. Cons: "exactly one" lives in application code, every query needs OR conditions. Alternatives: a `CheckConstraint` to enforce it in the DB, or model "me" as a special contact so every participant is a contact.

**Q11. What database constraints would you add?**
XOR checks for payer and participant; `0 ≤ settled_amount ≤ amount`; `amount > 0`. The "splits sum to total" invariant spans rows and cannot be a simple check — enforce it in a transaction-level validation or a deferred trigger.

**Q12. How would you compute balances in SQL instead of Python?**
`TransactionSplit.objects.filter(...).aggregate(balance=Sum(Case(When(transaction__payer_user=user, then=F("amount") - F("settled_amount")), default=-(F("amount") - F("settled_amount")))))` plus a similar aggregate for individual entries — one query, no row transfer.

**Q13. What are the implications of `CONN_MAX_AGE = 0` with a transaction-mode pooler?**
A new client connection per request (TLS handshake each time) but no idle connections held; transaction pooling breaks session features (server-side cursors, `SET`, advisory locks), none of which SpendLog uses.

## Related chapters
- [07_DATABASE](../07_DATABASE/01_DATABASE_FILE_AND_SCHEMA_MAP.md)
