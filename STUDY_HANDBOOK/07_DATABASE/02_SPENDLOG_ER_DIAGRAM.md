# 02 — SpendLog ER Diagram

> **Module:** 07 Database · **Source:** [backend/accounts/models.py](../../backend/accounts/models.py) and migration `0007` (the current schema) · Verified (code)

---

## 1. The diagram

```mermaid
erDiagram
    auth_user {
        integer id PK
        varchar username UK
        varchar password "pbkdf2 hash"
    }
    accounts_contact {
        bigint id PK
        integer owner_id FK
        varchar name "UK with owner_id"
        timestamptz created_at
    }
    accounts_transaction {
        bigint id PK
        integer payer_user_id FK "nullable"
        bigint payer_contact_id FK "nullable"
        numeric total_amount "10,2"
        text note
        timestamptz transaction_datetime
        timestamptz created_at
    }
    accounts_transactionsplit {
        bigint id PK
        bigint transaction_id FK "CASCADE"
        integer user_id FK "nullable"
        bigint contact_id FK "nullable"
        numeric amount "10,2"
        numeric settled_amount "default 0"
    }
    accounts_individualtransaction {
        bigint id PK
        bigint contact_id FK
        varchar direction "lend or borrow"
        numeric amount "10,2"
        numeric settled_amount "default 0"
        text note
        timestamptz transaction_datetime
        timestamptz created_at
    }

    auth_user ||--o{ accounts_contact : "owns (owner_id, PROTECT)"
    auth_user |o--o{ accounts_transaction : "pays (payer_user_id, PROTECT)"
    accounts_contact |o--o{ accounts_transaction : "pays (payer_contact_id, PROTECT)"
    accounts_transaction ||--|{ accounts_transactionsplit : "split into (CASCADE)"
    auth_user |o--o{ accounts_transactionsplit : "participates (user_id, PROTECT)"
    accounts_contact |o--o{ accounts_transactionsplit : "participates (contact_id, PROTECT)"
    accounts_contact ||--o{ accounts_individualtransaction : "lend/borrow (PROTECT)"
```

## 2. How to read it

| Symbol | Meaning |
|---|---|
| `\|\|--o{` | exactly one (left) to zero-or-more (right) |
| `\|o--o{` | zero-or-one (left, because the FK is nullable) to zero-or-more (right) |
| `\|\|--\|{` | exactly one to one-or-more (a valid transaction always has at least one split — the payer's) |
| PK / FK / UK | primary key / foreign key / unique |

## 3. What to notice

1. **Only `accounts_contact` has an owner column.** Every other table reaches the user through a contact or a payer column. Ownership queries are therefore joins (`payer_contact__owner`, `contact__owner`).
2. **Two "either/or" pairs.** `payer_user_id`/`payer_contact_id` on transactions and `user_id`/`contact_id` on splits. The database allows both or neither to be set; the serializer enforces "exactly one". (A `CheckConstraint` could enforce it in the database.)
3. **`TransactionSplit` is the hub.** It joins transactions to people *and* carries the money state (`amount`, `settled_amount`). Balances are computed from it, never from `total_amount`.
4. **`IndividualTransaction` is separate from transactions.** A lend/borrow entry is a one-to-one loan: no splits, no payer, just a direction. Keeping it in its own table avoided bending the split model to fit loans.
5. **Only one `CASCADE`.** Deleting a transaction deletes its splits; everything else is `PROTECT`, so deleting a user or a contact that is still referenced fails.

## 4. The same data, as an example

You (user 1) paid ₹450 for dinner with alice (contact 4) and bob (contact 7); alice paid back ₹100. Separately, you lent alice ₹500.

**accounts_transaction**

| id | payer_user_id | payer_contact_id | total_amount | note |
|---|---|---|---|---|
| 12 | 1 | NULL | 450.00 | Dinner |

**accounts_transactionsplit**

| id | transaction_id | user_id | contact_id | amount | settled_amount |
|---|---|---|---|---|---|
| 30 | 12 | 1 | NULL | 150.00 | 150.00 ← payer, auto-settled |
| 31 | 12 | NULL | 4 | 150.00 | 100.00 |
| 32 | 12 | NULL | 7 | 150.00 | 0.00 |

**accounts_individualtransaction**

| id | contact_id | direction | amount | settled_amount |
|---|---|---|---|---|
| 9 | 4 | lend | 500.00 | 0.00 |

Alice's balance with you = (150 − 100) + (500 − 0) = **+₹550** (she owes you). Bob's = **+₹150**.

## Related chapters
- [03_TABLES_FIELDS_AND_RELATIONSHIPS.md](03_TABLES_FIELDS_AND_RELATIONSHIPS.md)
- [04_BACKEND/08_MODELS_AND_ORM.md](../04_BACKEND/08_MODELS_AND_ORM.md)
