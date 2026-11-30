# Phase 3 — Transactions, Balances and Settlement (2026-09-30 → 2026-10-09)

> **Module:** 01 Project Evolution · **Commits:** 18 (`0599265` … `868086f`) · **Status of facts:** Verified (git)

The densest ten days of the project. Almost everything a user does in SpendLog today was built here.

## 1. What was built, in order

| Date | Commit | Feature | Backend | Frontend |
|---|---|---|---|---|
| 09-30 | `0599265` | **Transactions with splits** | Migrations `0002`–`0004`; `TransactionSerializer` with `validate`/`create`; `transaction_list`, `transaction_detail` | `/transactions`, `/transactions/new` (748-line form), `/transactions/[id]` |
| 10-01 | `7e4061f` | Transaction page styling | — | — |
| 10-01 | `a5f9f0a` | **Contact balance and ledger** | `balance_view`, `/contacts/<pk>/balance/` | `/contacts/[id]`, `services/balance.ts` |
| 10-02 | `e8ed379` | **Settlement v1** | Migration `0005` (`settled` boolean), `settle_split_view`, `unsettle_split_view` | Settle buttons |
| 10-03 | `f7730ac` | **UI 1.0** | — | `(main)/layout.tsx`, `BottomNav`, `FAB`, `/profile`, **`CreateTransactionModal`** (replaces the `/transactions/new` page in the UI) |
| 10-03 | `c020024`, `a719bb7` | LAN testing on a phone | LAN IPs in `ALLOWED_HOSTS`/CORS | `allowedDevOrigins` |
| 10-03 | `c81fe9d` | Sort | — | Sort sheets |
| 10-03 | `ac1a0d5`, `3ee00c9` | **Profile net balance** | `profile_balance_view` | Profile page |
| 10-05 | `8570b2b` | **Settlement v2** | Migration `0006`: `settled_amount` decimal with a data migration; partial settlement | Settle-by-amount sheet |
| 10-06 | `5f533bd` | **Settlement-aware editing** | `TransactionSerializer.update` (+340 lines) | `/transactions/[id]/edit` (1,312 lines) |
| 10-07 | `c349dcc` | Edit/detail UI | — | — |
| 10-07 | `527acd0` | **Contact delete protection** | `contact_detail` DELETE refuses if splits exist | Error dialog |
| 10-07 | `3a44bd2` | **Individual lend/borrow** | Migration `0007`, `IndividualTransactionSerializer`, settle/unsettle views | Contact page form |
| 10-08 | `ccef783` | Protect settled individual entries | `delete_individual_transaction_view` | Delete button only when unsettled |
| 10-09 | `84ac18f` | **Calculator keypad** | — | `AmountKeypad.tsx` (599 lines) |
| 10-09 | `868086f` | Profile includes lend/borrow | `profile_balance_view` | — |

## 2. The key design change: settlement v1 → v2

**v1** (`e8ed379`) stored `settled = BooleanField(default=False)` on each split. The balance only summed unsettled splits:

```python
# backend/accounts/views.py at commit e8ed379 (historical)
unsettled_splits = TransactionSplit.objects.filter(settled=False).filter(
    Q(transaction__payer_user=user, contact=contact) | Q(transaction__payer_contact=contact, user=user)
)
```

The limit: a share is either fully paid or not paid. Real life has partial repayments ("she paid ₹100 of ₹150").

**v2** (`8570b2b`) replaced the boolean with `settled_amount = DecimalField(default=0)`. Migration `0006` did it in three steps — add the new column, copy data (`settled=True` → `settled_amount = amount`), drop the old column:

```python
# backend/accounts/migrations/0006_remove_transactionsplit_settled_and_more.py (current file)
def migrate_settlement_data(apps, schema_editor):
    TransactionSplit = apps.get_model("accounts", "TransactionSplit")
    for split in TransactionSplit.objects.all():
        if split.settled:
            split.settled_amount = split.amount
        else:
            split.settled_amount = 0
        split.save(update_fields=["settled_amount"])
```

After v2, every "is it settled?" check became arithmetic:

| Question | Expression |
|---|---|
| How much is still owed? | `amount - settled_amount` |
| Fully settled? | `settled_amount == amount` |
| Any settlement activity? | `settled_amount > 0` |

These three expressions now appear throughout serializers, views and pages. [07_DATABASE/06_MIGRATIONS.md](../07_DATABASE/06_MIGRATIONS.md) explains data migrations in detail.

## 3. Why "settlement-aware" editing was needed

Once money can be partly repaid, editing becomes dangerous. If Meghnaa has already paid you ₹100 of her ₹150 share and you change the dinner total, what does her ₹100 mean? `5f533bd` answered with locks:

| Situation | Rule (in `TransactionSerializer.update`) |
|---|---|
| Any *non-payer* has settled anything | Total amount cannot change; payer cannot change |
| A participant has settled anything | They cannot be removed |
| Payer's own share | Always editable (its auto-settlement is not "real" settlement) |
| Payer changes | Old payer becomes a normal participant (auto-settlement removed); new payer gets auto-settled |

The full logic is walked through in [04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md](../04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md). One rule meant to block changing a settled participant's amount was unreachable code until it was fixed on 2026-12-01 in `646b8bd` (finding F1, see [14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md](../14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md)).

## 4. Pages vs modals

`0599265` built `/transactions/new` as a full page. Three days later `f7730ac` introduced `CreateTransactionModal` and the transactions list opened the modal instead. The same happened with editing (`/transactions/[id]/edit` on 10-06, `EditTransactionModal` on 10-13). Both old pages still exist and still work, but no link reaches them. They are useful for study — the same logic in two shapes — and are candidates for deletion.

## 5. Concepts this phase introduced

| Concept | Where to study it |
|---|---|
| Nested writable serializers (`splits = TransactionSplitSerializer(many=True)`) | [04_BACKEND/06_SERIALIZERS.md](../04_BACKEND/06_SERIALIZERS.md) |
| `transaction.atomic()` and `bulk_create` | [04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md](../04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md) |
| `Q` objects for OR queries | [07_DATABASE/05_DJANGO_ORM_AND_SQL.md](../07_DATABASE/05_DJANGO_ORM_AND_SQL.md) |
| Data migrations with `RunPython` | [07_DATABASE/06_MIGRATIONS.md](../07_DATABASE/06_MIGRATIONS.md) |
| Balance computation | [09_FEATURE_WALKTHROUGHS/08_CONTACT_BALANCE_AND_LEDGER.md](../09_FEATURE_WALKTHROUGHS/08_CONTACT_BALANCE_AND_LEDGER.md) |
| Bottom sheets, FAB, mobile layout | [06_FRONTEND/03_COMPONENTS_STATE_PROPS_AND_HOOKS.md](../06_FRONTEND/03_COMPONENTS_STATE_PROPS_AND_HOOKS.md) |

Previous: [Phase 2](03_PHASE_02_DATA_MODEL_AND_CONTACTS.md) · Next: [Phase 4](05_PHASE_04_UI_PWA_AND_DEPLOYMENT.md)
