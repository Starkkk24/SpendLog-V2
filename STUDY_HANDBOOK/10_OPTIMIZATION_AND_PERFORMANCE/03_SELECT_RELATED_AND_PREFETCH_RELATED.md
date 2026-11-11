# 03 — `select_related` and `prefetch_related`

> **Module:** 10 Optimization & Performance · **Source:** [views.py](../../backend/accounts/views.py) · SQL captured during the audit: [07_DATABASE/05_DJANGO_ORM_AND_SQL.md](../07_DATABASE/05_DJANGO_ORM_AND_SQL.md)

---

## 1. The two tools side by side

| | `select_related(...)` | `prefetch_related(...)` |
|---|---|---|
| Works on | Forward `ForeignKey` / `OneToOne` (one related object per row) | Reverse foreign keys ("many" side), many-to-many, **and** anything reached through them |
| SQL | Adds a `JOIN` to the **same** query | Runs **one extra query per relation** with `WHERE id IN (…)` and joins the results in Python |
| Total queries | 1 | 1 + (number of relations listed) |
| Good when | Following a single parent | Following a list of children |
| Caveat | Wide rows; many joins can get heavy | More round trips (but constant); memory for the `IN` lists |

## 2. SpendLog uses both, in one queryset

```python
# backend/accounts/views.py:141-153
def get_user_transactions(user):
    # Loads everything TransactionSerializer reads, so the
    # query count stays constant regardless of row count.
    return Transaction.objects.filter(
        Q(payer_user=user) |
        Q(payer_contact__owner=user)
    ).select_related(
        "payer_user",
        "payer_contact"
    ).prefetch_related(
        "splits__user",
        "splits__contact"
    )
```

| Part | Relation type | Tool | Why |
|---|---|---|---|
| `payer_user`, `payer_contact` | forward FK, one per transaction | `select_related` | Joined into query 1 |
| `splits` | reverse FK, many per transaction | `prefetch_related` | Query 2 |
| `splits__user` | forward FK **of each split** | `prefetch_related` (through `splits`) | Query 3 |
| `splits__contact` | forward FK of each split | `prefetch_related` | Query 4 |

`"splits__user"` implies `"splits"`, so splits do not need to be listed separately. Four queries total, for any number of transactions (Verified (run): 4 at 10 and at 50 transactions; `test_list_query_count_is_constant` asserts ≤ 4).

## 3. `select_related` across two hops

```python
# views.py — settle_split_view
TransactionSplit.objects.select_related(
    "transaction", "contact", "user",
    "transaction__payer_user", "transaction__payer_contact",
).get(id=split_id)
```

One query loads the split, its transaction, both of the transaction's payers, and the split's own participant — everything the authorization check touches. Double underscores follow the chain (split → transaction → payer).

```python
# views.py — profile_balance_view
TransactionSplit.objects.filter(...).select_related("contact", "transaction", "transaction__payer_contact")
```

Here the same table (`accounts_contact`) is joined twice, once as the split's contact and once as the payer contact; Django gives the second join an alias (`T5` in the captured SQL).

## 4. Two techniques that need no extra loading at all

### Use the `_id` column
```python
if payer_contact and payer_contact.owner_id != user.id:     # no query
# instead of
if payer_contact and payer_contact.owner != user:           # loads the owner User
```
Changed throughout the serializers in `16b79a8`. `test_own_contact_validates_without_queries` asserts the individual-transaction validation now runs **0** queries.

### Do the work in the database
```python
contact_splits(user, contact).filter(settled_amount__lt=F("amount")).update(settled_amount=F("amount"))
```
One `UPDATE` instead of loading rows and saving each. Used by settle-all.

## 5. Pitfalls

| Pitfall | Effect | In SpendLog |
|---|---|---|
| Filtering a prefetched relation inside the loop (`obj.splits.filter(...)`) | Ignores the prefetch cache → new query per object | Avoided: `obj.splits.all()` uses the cache |
| Serializing an object fetched *without* the optimized queryset | Extra queries | Avoided by re-fetching after `save()` (see [04_QUERY_OPTIMIZATION_IN_SPENDLOG.md](04_QUERY_OPTIMIZATION_IN_SPENDLOG.md)) |
| Stale prefetch cache after writes | Response shows old splits | The PATCH view re-fetches for exactly this reason (comment: "the prefetched splits are stale after update() creates or deletes splits") |
| `select_related` pulls all columns | Bigger rows (including the user's password hash) | Present; harmless at this size; `.only()` would trim it |
| Over-prefetching | Queries for data you never use | Not observed |

## 6. Decision guide

```mermaid
flowchart TD
    A["Will I access a related object for many rows?"] -->|no| Z["No change needed"]
    A -->|yes| B{"Is it one object per row<br/>(forward FK)?"}
    B -->|yes| C{"Reached directly from the rows<br/>I am querying?"}
    C -->|yes| S["select_related('fk')"]
    C -->|"no — through a collection"| P2["prefetch_related('children__fk')"]
    B -->|"no — a collection"| P["prefetch_related('children')"]
    S --> T["Pin it with a query-count test"]
    P --> T
    P2 --> T
```

## Related chapters
- [02_N_PLUS_ONE_QUERY_PROBLEM.md](02_N_PLUS_ONE_QUERY_PROBLEM.md)
- [04_BACKEND/08_MODELS_AND_ORM.md](../04_BACKEND/08_MODELS_AND_ORM.md)
