# 02 — The N+1 Query Problem

> **Module:** 10 Optimization & Performance · **Source:** [serializers.py:40-116](../../backend/accounts/serializers.py#L40-L116), `git show 423c7d1:backend/accounts/views.py`

---

## 1. Definition

An **N+1 problem** happens when code runs **1** query to fetch a list of N rows, then **one more query per row** (N) to fetch something related to each row. The total grows with the data: 1 + N, or worse, 1 + N × k.

ORMs make it easy to create by accident, because accessing a related object *looks* like reading an attribute:

> *Illustrative example — not SpendLog code.*
> ```python
> for transaction in Transaction.objects.all():   # 1 query
>     print(transaction.payer_contact.name)        # +1 query per transaction (if not loaded)
> ```

## 2. SpendLog's real N+1, reconstructed

Before `16b79a8`, the transaction list was:

```python
# views.py at commit 423c7d1 (historical)
transactions = Transaction.objects.filter(
    Q(payer_user=request.user) | Q(payer_contact__owner=request.user)
).prefetch_related("splits")
serializer = TransactionSerializer(transactions, many=True)
```

`prefetch_related("splits")` was already there, so the splits themselves were loaded in one query. But look at what the serializer touches for **each** transaction and **each** split:

```python
# TransactionSerializer
def get_payer_user_name(self, obj):
    return obj.payer_user.username if obj.payer_user else None     # payer_user → query
def get_payer_contact_name(self, obj):
    return obj.payer_contact.name if obj.payer_contact else None   # payer_contact → query

# TransactionSplitSerializer
def get_user_name(self, obj):
    return obj.user.username if obj.user else None                 # split.user → query
def get_contact_name(self, obj):
    return obj.contact.name if obj.contact else None               # split.contact → query
```

Note: `if obj.payer_user` itself triggers the lookup. Django only skips the query when the foreign-key column is `NULL` (then it knows the answer is `None`).

### Counting the queries

For a transaction with you plus 2 contacts as participants (3 splits) and one payer:

| Access | Queries |
|---|---|
| The payer (user *or* contact; the other FK is `NULL` → free) | 1 |
| Your split's `user` | 1 |
| Two contact splits' `contact` | 2 |
| **Per transaction** | **4** |

Plus 2 base queries (transactions, prefetched splits) → **4N + 2**. Measured (Verified (run), in-memory SQLite, same data for both versions):

| N transactions | 4N + 2 | Measured, old code | Measured, current code |
|---|---|---|---|
| 10 | 42 | **42** | **4** |
| 50 | 202 | **202** | **4** |

## 3. Why it hurt more after deployment

Locally, SQLite is a file inside the same process; 200 queries are nearly free. In production each query travels from Render to Supabase and back. Whatever that round trip costs, the old list paid it ~200 times for 50 transactions; the new one pays it 4 times. *(No production timing exists to quantify this. The commit timing — optimization started 11 days after the first deployment — is consistent with the slowdown becoming noticeable; inferred.)*

## 4. How to spot N+1 problems

| Sign | Tool |
|---|---|
| A loop (or `many=True` serializer) that touches `obj.<foreign_key>` | Code reading |
| Query count grows when you add rows | `CaptureQueriesContext` in a test (SpendLog's approach) |
| Many near-identical SQL statements differing only in an id | `connection.queries`, or logging the `django.db.backends` logger |
| Slow list endpoints only in production | Request timing |

## 5. The fix in one sentence

Tell the ORM, *before* iterating, which related objects you will need — `select_related` for single foreign keys (joined into the main query), `prefetch_related` for collections and for relations reached through them (one extra query each). See [03_SELECT_RELATED_AND_PREFETCH_RELATED.md](03_SELECT_RELATED_AND_PREFETCH_RELATED.md).

> **Try it (milestone M7):** on a scratch branch, remove `.select_related(...)` and `.prefetch_related(...)` from `get_user_transactions()` in `views.py` and run `USE_SUPABASE=False python manage.py test accounts.tests.TransactionQueryCountTests`. `test_list_query_count_is_constant` fails, showing the N+1 is back. Revert afterwards.

## Related chapters
- [04_QUERY_OPTIMIZATION_IN_SPENDLOG.md](04_QUERY_OPTIMIZATION_IN_SPENDLOG.md)
- [08_OPTIMIZATION_V1_CASE_STUDY.md](08_OPTIMIZATION_V1_CASE_STUDY.md)
