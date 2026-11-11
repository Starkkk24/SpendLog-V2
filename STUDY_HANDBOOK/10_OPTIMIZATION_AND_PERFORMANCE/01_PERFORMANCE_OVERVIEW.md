# 01 — Performance Overview

> **Module:** 10 Optimization & Performance · **Evidence policy:** every number in this module is either (a) a **query count measured locally** during the audit on in-memory SQLite, or (b) a **configuration value** from the code. **No timings — local or production — are claimed**, because none exist in the repository and local SQLite timings say nothing about a networked production database.

---

## 1. What "performance" means for SpendLog

| Dimension | User-visible effect | Main lever in SpendLog |
|---|---|---|
| **Backend query count** | Slow screens once the database is remote | `select_related`, `prefetch_related`, bulk updates |
| **Number of HTTP requests** | Waiting on every navigation | TanStack Query caching (`staleTime` 2 min) |
| **Connection setup** | Per-request overhead to Supabase | Pooler port 6543; `CONN_MAX_AGE = 0` |
| **Cold starts** *(inferred)* | First request after idle is slow | Not addressed in code; the session survives 5xx during refresh |
| **Payload size** | Mobile data, parse time | Whole lists are returned (no pagination) |
| **Frontend rendering** | Jank on large lists | Derived lists recomputed each render; fine at current sizes |

## 2. The single most important idea

With a database across the network, **each SQL query costs at least one round trip**. A page that runs 200 small queries pays 200 round trips, however fast each query executes. Reducing the *number* of queries is therefore the highest-value optimization — and it is exactly what SpendLog's October work did.

## 3. Summary of measured results

Old code = views and serializers from commit `423c7d1` (the last commit before the optimization work), run side by side with the current code on the **same** in-memory dataset (52 transactions, 158 splits, 10 personal entries). Both versions returned the **same balances** (Verified (run)).

| Endpoint | Before | After | Grows with data? |
|---|---|---|---|
| `GET /transactions/` (10 txns × 3 splits) | 42 | **4** | before: yes · after: no |
| `GET /transactions/` (50 txns × 3 splits) | 202 | **4** | |
| `GET /transactions/<id>/` (2 splits) | 6 | **4** | |
| `GET /transactions/<id>/` (6 splits) | 10 | **4** | |
| `GET /contacts/<id>/balance/` | 109 | **3** | |
| `GET /profile/balance/` | 164 | **2** | |

Full method and analysis: [08_OPTIMIZATION_V1_CASE_STUDY.md](08_OPTIMIZATION_V1_CASE_STUDY.md).

## 4. Chapters in this module

| Chapter | Topic |
|---|---|
| [02_N_PLUS_ONE_QUERY_PROBLEM.md](02_N_PLUS_ONE_QUERY_PROBLEM.md) | The problem, demonstrated with SpendLog's own serializer |
| [03_SELECT_RELATED_AND_PREFETCH_RELATED.md](03_SELECT_RELATED_AND_PREFETCH_RELATED.md) | The two tools and when to use each |
| [04_QUERY_OPTIMIZATION_IN_SPENDLOG.md](04_QUERY_OPTIMIZATION_IN_SPENDLOG.md) | Every optimized query, endpoint by endpoint |
| [05_FRONTEND_CACHE_OPTIMIZATION.md](05_FRONTEND_CACHE_OPTIMIZATION.md) | TanStack Query as a performance tool |
| [06_API_LATENCY_AND_DATABASE_LATENCY.md](06_API_LATENCY_AND_DATABASE_LATENCY.md) | Where time goes; what is and is not known |
| [07_MEASURING_QUERIES_AND_TIMING.md](07_MEASURING_QUERIES_AND_TIMING.md) | How SpendLog measures (query-count tests) and how to add timing |
| [08_OPTIMIZATION_V1_CASE_STUDY.md](08_OPTIMIZATION_V1_CASE_STUDY.md) | The whole story with before/after code and numbers |

## 5. Remaining bottlenecks (known, unmeasured)

| Bottleneck | Why it may matter | Possible fix |
|---|---|---|
| No pagination on `/transactions/` | Payload and serialization grow linearly | Cursor pagination + infinite scroll |
| Balance/profile loops in Python | O(rows) work per request | `aggregate()`/`annotate()` with `Sum` and `Case` |
| `CONN_MAX_AGE = 0` | Connection setup on every request | Measure; try `CONN_MAX_AGE = 60` + `CONN_HEALTH_CHECKS = True` |
| Cold starts (free hosting, inferred) | Seconds on the first request | Paid instance or keep-alive ping |
| `select_related("payer_user")` loads every user column | Slightly bigger rows | `.only(...)` |
| Broad cache invalidation | Extra refetches after writes | Narrower keys or `setQueryData` |
