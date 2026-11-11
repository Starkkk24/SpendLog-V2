# 04 — Query Optimization in SpendLog, Endpoint by Endpoint

> **Module:** 10 Optimization & Performance · **Evidence:** diffs of `9f8923c` and `16b79a8`; query counts measured during the audit by running the views from `423c7d1` and the current views on the same in-memory SQLite dataset (Verified (run)); query-count tests in [tests.py](../../backend/accounts/tests.py)

---

## 1. Transaction list and detail

**Before** (`423c7d1`):
```python
# list
Transaction.objects.filter(Q(payer_user=request.user) | Q(payer_contact__owner=request.user)).prefetch_related("splits")
# detail
get_object_or_404(Transaction.objects.filter(Q(payer_user=request.user) | Q(payer_contact__owner=request.user)), id=pk)
```

**After** (`16b79a8`): both use `get_user_transactions(user)` (select + prefetch, see [03](03_SELECT_RELATED_AND_PREFETCH_RELATED.md)).

| Measurement | Before | After |
|---|---|---|
| List, 10 transactions × 3 splits | 42 | 4 |
| List, 50 transactions × 3 splits | 202 | 4 |
| Detail, 2 splits | 6 | 4 |
| Detail, 6 splits | 10 | 4 |

Locked in by `test_list_query_count_is_constant` (5 vs 50 transactions → same count, ≤ 4) and `test_detail_query_count_is_constant` (1 vs 5 contacts → same, ≤ 4).

## 2. Create and update responses

**Before:** `return Response(serializer.data, status=…)` — serializing the object returned by `create()`/`update()`, which has no prefetched relations.

**After:**
```python
transaction_obj = serializer.save()
transaction_obj = get_user_transactions(request.user).get(id=transaction_obj.id)
return Response(TransactionSerializer(transaction_obj).data, status=201)
```

| Why | Effect |
|---|---|
| The new object's splits and people are not loaded | Serializing it directly would query per split |
| After `update()`, the instance's prefetch cache still holds the **old** splits | The response could show removed splits or miss new ones |
| Re-fetching costs a constant 4 queries | Correct *and* bounded |

Tests: `test_patch_response_reflects_new_and_removed_splits`, `test_create_response_includes_split_names`.

## 3. Ownership checks without queries

**Before:** `payer_contact.owner != user`, `split_contact.owner != user`, `contact.owner != user` — each loads a `User`.
**After:** `…owner_id != user.id`.

`test_query_count_grows_by_one_per_participant` pins creation cost: going from 2 to 10 participants adds **exactly 8** queries — the one primary-key lookup per participant id that `PrimaryKeyRelatedField` must do; nothing else per participant. `test_own_contact_validates_without_queries` asserts individual-transaction validation runs **0** queries.

## 4. Contact balance

**Before** (`423c7d1`, condensed): three separate passes —

```python
relevant_splits = TransactionSplit.objects.filter(Q(...) | Q(...))       # no select_related
for split in relevant_splits:            # balance pass: split.transaction → 1 query per split
    ...
all_individual_transactions = IndividualTransaction.objects.filter(contact=contact)
for individual_transaction in all_individual_transactions: ...            # balance pass 2
splits = relevant_splits.filter(settled_amount__gt=0 or __lt=F("amount")) # tab filter: another query
splits = splits.select_related("transaction", "transaction__payer_user", "transaction__payer_contact")
individual_transactions = all_individual_transactions.filter(...)         # another query
for split in splits: ... ; for individual_transaction in individual_transactions: ...
```

**After** (`16b79a8`, then refactored into `contact_ledger` in `7b2683b`): one pass over `contact_splits(...).select_related("transaction")` and one over the individual entries, building every row once; tabs are filtered in Python from the same rows.

| Measurement | Before | After |
|---|---|---|
| Balance with the audit dataset (either tab) | 109 | 3 |
| Same balance value returned? | 21.00 | 21.00 ✔ |

Locked in by `ContactBalanceTests.test_query_count_is_constant` (3 rows vs 63 rows → same, ≤ 3).

## 5. Profile balance

**Before** (`423c7d1`): `TransactionSplit.objects.filter(...)` with no `select_related`, then `split.transaction` and `transaction.payer_user`/`payer_contact` per split; individual entries without `select_related("contact")`.

**After:** `select_related("contact", "transaction", "transaction__payer_contact")` and `select_related("contact")` (first in `9f8923c`, refined in `8e648b9` when per-contact rows were added).

| Measurement | Before | After |
|---|---|---|
| Profile with the audit dataset | 164 | 2 |
| Same `profile_balance`? | 181.00 | 181.00 ✔ |

Locked in by `ProfileBalanceTests.test_query_count_is_constant` (≤ 3).

## 6. Settle all (designed efficient from the start)

```python
contact_splits(user, contact).filter(settled_amount__lt=F("amount")).update(settled_amount=F("amount"))
IndividualTransaction.objects.filter(contact=contact, settled_amount__lt=F("amount")).update(settled_amount=F("amount"))
```

Two `UPDATE` statements regardless of how many rows are settled; 7 statements including the reads and `BEGIN`/`COMMIT` (Verified (run)).

## 7. Writes that are already minimal

| Write | Statements |
|---|---|
| Create transaction | per-participant PK lookups + `INSERT` transaction + one bulk `INSERT` of splits |
| Settle/unsettle split | 1 `SELECT` with joins + 1 `UPDATE … SET settled_amount` (`update_fields`) |
| Contact delete | `SELECT 1 … LIMIT 1` (`exists()`) + `DELETE` |

## 8. What was not optimized (and does not need to be yet)

| Item | Note |
|---|---|
| `GET /contacts/` | Already 1 query |
| Admin list pages | N+1 on FK columns; operator-only |
| Payload size | No pagination; fine for personal data volumes |
| Python loops in balance/profile | O(rows), but rows are already in memory |

## Related chapters
- [08_OPTIMIZATION_V1_CASE_STUDY.md](08_OPTIMIZATION_V1_CASE_STUDY.md)
- [07_DATABASE/05_DJANGO_ORM_AND_SQL.md](../07_DATABASE/05_DJANGO_ORM_AND_SQL.md)
