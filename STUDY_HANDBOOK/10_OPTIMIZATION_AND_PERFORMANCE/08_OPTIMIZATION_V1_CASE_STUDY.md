# 08 — Case Study: "Optimization v1" (2026-10-28 → 2026-10-29)

> **Module:** 10 Optimization & Performance · **Commits:** `9f8923c` backend optimization-01 · `5bac818` TanStack Query caching · `dde5ef7` cache tuning · `16b79a8` optimization v1 · **Measurement:** query counts, local in-memory SQLite, run during the audit (2026-11-07). **No production timings exist.**

This is the chapter to tell as a story in an interview.

---

## 1. Original problem

After the first deployment (2026-10-17: Vercel + Render + Supabase), every Django query became a network round trip to a remote PostgreSQL server. Several endpoints ran a number of queries proportional to the user's data. *(That users perceived slowness is inferred from the timing and the commit names; no complaint or measurement is recorded.)*

## 2. Original implementation

| Endpoint | Pattern (commit `423c7d1`) |
|---|---|
| `GET /transactions/` | `prefetch_related("splits")` only; serializer then reads `payer_user`, `payer_contact`, `split.user`, `split.contact` per row |
| `GET /transactions/<id>/` | No prefetching at all |
| `POST`/`PATCH /transactions/` | Response serialized from an un-prefetched object |
| `GET /contacts/<id>/balance/` | Separate passes for the balance and for the tab, each touching `split.transaction` per row |
| `GET /profile/balance/` | No `select_related`; payer looked up per split |
| Serializer ownership checks | `contact.owner != user` (loads the owner) |
| Frontend | `useEffect` + `useState` per page — refetch on every visit |
| Token refresh | Parallel 401s each triggered their own refresh |

## 3. Why it was inefficient

The N+1 pattern: 1 query for the list + k queries per row. For the list with 3 splits per transaction, **4N + 2** queries. On the network, each query costs a round trip, so total time grew linearly with history size. On the frontend, every tab switch re-downloaded data that had not changed.

## 4. Optimized implementation

```python
# backend/accounts/views.py — the centrepiece of 16b79a8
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

| Change | Commit |
|---|---|
| `get_user_transactions()` used by list, detail, and the re-fetch after create/update | `16b79a8` |
| `owner_id != user.id` in serializers | `16b79a8` |
| Balance computed in one pass, tabs filtered in Python from the same rows | `16b79a8` |
| `select_related` in the profile view | `9f8923c` |
| Supabase default port `5432 → 6543` (pooler) | `9f8923c` |
| Shared `refreshPromise` in `lib/api.ts` | `9f8923c` |
| TanStack Query on every page; `staleTime` 30 s → 2 min, `gcTime` 5 → 10 min | `5bac818`, `dde5ef7` |
| Modals read user/contacts with `fetchQuery` | `16b79a8` |
| **539 lines of query-count tests** | `16b79a8` |

## 5. What changed — measured

Old = views + serializers from `423c7d1`; new = current code; **same** in-memory SQLite dataset (52 transactions, 158 splits, 10 individual entries); both produced identical balances.

| Endpoint | Before | After | Reduction |
|---|---|---|---|
| `GET /transactions/` (10 × 3 splits) | 42 | 4 | 90 % |
| `GET /transactions/` (50 × 3 splits) | 202 | 4 | 98 % |
| `GET /transactions/<id>/` (6 splits) | 10 | 4 | 60 % |
| `GET /contacts/<id>/balance/` | 109 | 3 | 97 % |
| `GET /profile/balance/` | 164 | 2 | 99 % |

The more important property is not the percentage but the **shape**: before, counts grew with data; after, they are constant (asserted by tests).

## 6. How the change works

```mermaid
flowchart LR
    subgraph Before["Before: 4N + 2"]
        B1["SELECT transactions"] --> B2["SELECT splits IN (…)"]
        B2 --> B3["for each transaction:<br/>SELECT payer"]
        B3 --> B4["for each split:<br/>SELECT user / contact"]
    end
    subgraph After["After: 4"]
        A1["SELECT transactions<br/>JOIN payer_user, payer_contact"] --> A2["SELECT splits IN (…)"]
        A2 --> A3["SELECT users IN (…)"]
        A2 --> A4["SELECT contacts IN (…)"]
    end
```

Django attaches the prefetched objects to each instance's cache; the serializer's `obj.splits.all()`, `obj.payer_contact`, `split.contact` then read from memory.

## 7. Evidence and its limits

| Evidence | Strength |
|---|---|
| Query counts before/after on identical data | Strong — deterministic and reproducible |
| Tests asserting constant counts | Strong — prevents regressions |
| Identical balance outputs | Good — the optimization did not change results on this dataset |
| Production response times | **None** |
| User-perceived speed | **None** (inferred only) |

## 8. Trade-offs

| Trade-off | Comment |
|---|---|
| `select_related` loads every column of the joined tables | Includes the user's password hash in memory (never serialized) |
| Re-fetch after write = 4 extra queries | Constant; buys correctness and response parity with GET |
| Tests pin exact counts | Legitimate changes must update the tests |
| Longer `staleTime` | Changes from another device appear up to 2 minutes late unless the tab regains focus |
| Python-side tab filtering | Reads all rows even for one tab; fine at personal-ledger scale |

## 9. Remaining bottlenecks

1. No pagination on `/transactions/`.
2. Per-request connection setup (`CONN_MAX_AGE = 0`) — unmeasured.
3. Cold starts on the hosting tier (inferred).
4. Python loops instead of SQL aggregation in balance/profile.
5. Broad cache invalidation after writes.

## 10. How to tell this story in 60 seconds

> "After deploying, the backend talked to a remote Postgres, and our list endpoints had a classic N+1 problem — the transaction list ran 4 queries per transaction. I centralised the visible-transactions query in one helper with `select_related` for the payers and `prefetch_related` for the splits and their people, re-fetched after writes so responses used the same path, and replaced owner lookups with `owner_id` comparisons. On the same test data, the list went from 202 queries to 4, the contact balance from 109 to 3, the profile from 164 to 2. Then I wrote tests that compare query counts on small and large datasets so it can't regress. On the frontend I added TanStack Query with a two-minute stale time so switching tabs doesn't refetch. I haven't measured production latency yet — that's the next step."

## Related chapters
- [01_PROJECT_EVOLUTION/06_PHASE_05_OPTIMIZATION.md](../01_PROJECT_EVOLUTION/06_PHASE_05_OPTIMIZATION.md)
- [13_INTERVIEW_PREPARATION/07_OPTIMIZATION_QUESTIONS.md](../13_INTERVIEW_PREPARATION/07_OPTIMIZATION_QUESTIONS.md)
