# 06 — API Latency and Database Latency

> **Module:** 10 Optimization & Performance · **Evidence level:** concepts and configuration only. **No latency was measured in production or recorded in the repository.**

---

## 1. Two kinds of latency

| | API latency | Database latency |
|---|---|---|
| Measured from | The browser | Django |
| Includes | DNS, TLS, the network to Render, Gunicorn queueing, Django processing (which includes all database time), the response transfer | Connection setup + each query's round trip + execution |
| Visible in | DevTools → Network → Timing | Django's `connection.queries` (with `DEBUG=True`), logs, database dashboards |

```mermaid
gantt
    title One GET /transactions/ (illustrative proportions, not measured)
    dateFormat X
    axisFormat %s
    section Browser ↔ Render
    request travels          :a1, 0, 2
    response travels         :a6, 12, 14
    section Django
    middleware, auth, view   :a2, 2, 3
    open DB connection (TLS) :a3, 3, 5
    4 queries × round trip   :a4, 5, 10
    serialize + render JSON  :a5, 10, 12
```

*The chart shows the order of the stages; its lengths are illustrative only.*

## 2. What SpendLog's code does about each stage

| Stage | Code-level improvement | Status |
|---|---|---|
| Number of API requests | TanStack Query cache | Done (`5bac818`, `dde5ef7`) |
| Number of DB queries per request | `select_related`, `prefetch_related`, bulk `update()` | Done (`9f8923c`, `16b79a8`); constant counts measured locally |
| DB connection setup | Pooler port 6543; `CONN_MAX_AGE = 0` | Configuration only; effect unmeasured |
| Cold starts | — | Not addressed (inferred to exist from the `lib/api.ts` comment) |
| Payload size | — | No pagination |

## 3. Expected vs measured — keeping them apart

| Claim | Type |
|---|---|
| The transaction list runs 4 queries instead of 4N + 2 | **Measured** (local SQLite) |
| Contact balance runs 3 instead of 109 on the audit dataset | **Measured** (local SQLite) |
| The list endpoint got faster in production | **Expected**, not measured |
| Pooler connections are cheaper than direct ones | **Expected** (general Supabase/PgBouncer behaviour) |
| `CONN_MAX_AGE = 60` would be faster | **Untested assumption** |

## 4. A measurement plan (if you want real numbers)

1. Pick three endpoints: `/transactions/`, `/contacts/<id>/balance/`, `/profile/balance/`.
2. Add temporary timing logs (see [07_MEASURING_QUERIES_AND_TIMING.md](07_MEASURING_QUERIES_AND_TIMING.md)) that print total view time, number of queries and total SQL time.
3. Call each endpoint 20 times from the deployed frontend after the service is warm; ignore the first call (cold start).
4. Record median and 95th percentile; compare `CONN_MAX_AGE = 0` vs `60`.
5. Write the results, with date, region and data size, into a new section of [08_OPTIMIZATION_V1_CASE_STUDY.md](08_OPTIMIZATION_V1_CASE_STUDY.md), labelled **production measurement**.

## Related chapters
- [07_DATABASE/08_DATABASE_CONNECTION_AND_LATENCY.md](../07_DATABASE/08_DATABASE_CONNECTION_AND_LATENCY.md)
- [07_MEASURING_QUERIES_AND_TIMING.md](07_MEASURING_QUERIES_AND_TIMING.md)
