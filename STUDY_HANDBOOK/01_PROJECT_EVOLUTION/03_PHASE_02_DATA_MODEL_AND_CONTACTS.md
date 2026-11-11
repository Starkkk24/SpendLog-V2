# Phase 2 — Data Model and Contacts (2026-07-27 → 2026-08-28)

> **Module:** 01 Project Evolution · **Commits:** 7 (`0242a16` … `bbc578e`) · **Status of facts:** Verified (git)

After a twelve-week pause, work resumed with the database schema — the foundation for everything SpendLog is about.

## 1. What was built

| Date | Commit | What changed |
|---|---|---|
| 07-27 | `0242a16` | First real models and migration `0001_initial.py`: `Contact`, `Transaction`, `TransactionSplit` |
| 07-27 | `3975885` | Models registered in the Django admin |
| 07-29 | `6898a87` | `ContactSerializer`, `contact_list` and `contact_detail` views, `/contacts/` URLs |
| 08-18 | `3c42192` | `services/auth.ts` created; `lib/api.ts` rewritten around an **Axios** instance with interceptors; `CODEBASE_STATE.md` written |
| 08-18 | `a89d9d1` | `SignupSerializer` (password confirmation); signup page uses the service layer |
| 08-21 | `706bdec` | Contacts page and `services/contacts.ts` |
| 08-28 | `bbc578e` | README rewritten (the version still in the repo) |

## 2. The first schema — and how it changed

The first `Transaction` model assumed **a contact always pays**:

```python
# backend/accounts/models.py at commit 0242a16 (historical)
class Transaction(models.Model):
    paid_by = models.ForeignKey(Contact, on_delete=models.PROTECT, related_name="transactions_paid")
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    ...

class TransactionSplit(models.Model):
    transaction = models.ForeignKey(Transaction, on_delete=models.PROTECT, related_name="splits")
    contact = models.ForeignKey(Contact, on_delete=models.PROTECT, related_name="transaction_splits")
    signed_amount = models.DecimalField(max_digits=10, decimal_places=2)
```

Three problems were discovered and fixed in Phase 3:

| Original design | Problem | Fix (migration) |
|---|---|---|
| `paid_by` → Contact only | *You* could not be the payer, because you are a `User`, not a `Contact` | `0003`: replaced by `payer_user` **or** `payer_contact` |
| Splits only point to a Contact | You could not have your own share | `0003`: added nullable `split.user` |
| `signed_amount` | A sign (+/−) on each split mixed "who owes whom" into the data | `0002`: renamed to `amount`; direction is now derived from who paid |
| Split `on_delete=PROTECT` | A transaction could not be deleted while it had splits | `0004`: changed to `CASCADE` |

The lesson: the model must represent *you* as well as your contacts. SpendLog solves it with two nullable foreign keys and an "exactly one" rule enforced in the serializer. [07_DATABASE/04_KEYS_CONSTRAINTS_AND_ON_DELETE.md](../07_DATABASE/04_KEYS_CONSTRAINTS_AND_ON_DELETE.md) discusses this "polymorphic participant" pattern and its trade-offs.

## 3. The service layer appears

`3c42192` is the commit where the frontend architecture took its current shape:

```text
Page component  →  services/auth.ts  →  lib/api.ts (Axios instance + interceptors)  →  Django
```

Before it, the signup page called `fetch("http://127.0.0.1:8000/signup/")` directly (as `CODEBASE_STATE.md` records). After it, no page builds a URL or a header itself. Study: [06_FRONTEND/04_SERVICES_AND_API_ABSTRACTION.md](../06_FRONTEND/04_SERVICES_AND_API_ABSTRACTION.md).

## 4. Concepts this phase introduced

| Concept | Where to study it |
|---|---|
| Models, fields, `ForeignKey`, `related_name`, `UniqueConstraint` | [04_BACKEND/08_MODELS_AND_ORM.md](../04_BACKEND/08_MODELS_AND_ORM.md) |
| Migrations | [07_DATABASE/06_MIGRATIONS.md](../07_DATABASE/06_MIGRATIONS.md) |
| `ModelSerializer`, `read_only_fields`, `serializer.save(owner=…)` | [04_BACKEND/06_SERIALIZERS.md](../04_BACKEND/06_SERIALIZERS.md) |
| Ownership filtering with `get_object_or_404(Contact, id=pk, owner=request.user)` | [05_AUTHENTICATION_AND_SECURITY/08_USER_OWNERSHIP_AND_DATA_ISOLATION.md](../05_AUTHENTICATION_AND_SECURITY/08_USER_OWNERSHIP_AND_DATA_ISOLATION.md) |
| Axios instance + interceptors | [06_FRONTEND/05_AXIOS_CLIENT_AND_INTERCEPTORS.md](../06_FRONTEND/05_AXIOS_CLIENT_AND_INTERCEPTORS.md) |
| Django admin | [04_BACKEND/01_DJANGO_PROJECT_STRUCTURE.md](../04_BACKEND/01_DJANGO_PROJECT_STRUCTURE.md) |

Previous: [Phase 1](02_PHASE_01_FOUNDATIONS_AND_AUTH.md) · Next: [Phase 3](04_PHASE_03_TRANSACTIONS_AND_SETTLEMENT.md)
