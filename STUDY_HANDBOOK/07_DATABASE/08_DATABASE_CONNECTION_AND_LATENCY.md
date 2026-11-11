# 08 — Database Connections and Latency

> **Module:** 07 Database · **Source:** [settings.py:119-133](../../backend/backend/settings.py#L119-L133) · **Evidence level:** concepts + SpendLog's settings + query counts measured locally. **No production latency was measured** — the repository contains none, and this handbook invents none.

---

## 1. Where time goes in one API request

```mermaid
flowchart LR
    A["Browser"] -- "① network to Render" --> B["Gunicorn/Django"]
    B -- "② open DB connection<br/>(TCP + TLS + auth)" --> C["Supabase pooler"]
    B -- "③ N queries × round trip" --> C
    B -- "④ Python work<br/>(serialize, loops)" --> B
    B -- "⑤ close connection" --> C
    B -- "⑥ network back" --> A
```

| Cost | Depends on | SpendLog's lever |
|---|---|---|
| ① ⑥ Browser ↔ Render | User's network, Render region, response size | (Cold starts on a sleeping free service add seconds — *inferred* from the code comment in `lib/api.ts`) |
| ② Connection setup | Distance Render ↔ Supabase; TLS handshake | `CONN_MAX_AGE` |
| ③ Query round trips | **Number of queries** × distance | `select_related`, `prefetch_related`, bulk updates |
| ④ Python time | Row counts | Small at SpendLog's scale |

The key relationship: **total database time ≈ (connection setup) + (number of queries × round-trip time) + (query execution time)**. With a remote database, round-trip time usually dominates execution time for small queries — so cutting the *number* of queries matters most.

## 2. Query counts — measured locally

Measured during the audit on in-memory SQLite (Verified (run)); these are counts, not timings:

| Endpoint | Queries now | Before the 2026-10-28/29 optimization commits (`9f8923c`, `16b79a8`) |
|---|---|---|
| `GET /transactions/` (10 transactions, 3 splits each) | 4 | 42 (old queryset re-created for comparison) |
| `GET /transactions/` (50 transactions) | 4 | 202 |
| `GET /transactions/<id>/` | 4 | grew with splits |
| `GET /contacts/<id>/balance/` | 3 | grew with rows |
| `GET /profile/balance/` | 2 | grew with rows |
| `POST /contacts/<id>/settle-all/` | 7 incl. `BEGIN`/`COMMIT` | (new feature) |

On a remote database every avoided query saves one network round trip. Whatever the real round-trip time between Render and Supabase is (not measured), going from 202 to 4 queries removes 198 of them.

## 3. `CONN_MAX_AGE = 0` — a new connection per request

| `CONN_MAX_AGE` | Behaviour | Pros | Cons |
|---|---|---|---|
| `0` (SpendLog) | Connect at the first query of a request, close at the end | Never holds idle connections; safe with poolers and serverless databases | Pays connection setup (TCP + TLS + auth) on **every** request |
| `60` (example) | Each worker keeps its connection for up to 60 s and reuses it | Saves setup on most requests | Holds connections open; with a transaction-mode pooler this is generally fine, with a direct connection it uses server slots |
| `None` | Keep forever | Fastest | Stale connections after network blips unless `CONN_HEALTH_CHECKS = True` |

Why `0` *(inferred)*: a pooler in front of PostgreSQL makes client connections relatively cheap, and `0` avoids holding connections from idle workers. A measured comparison (§5) would tell whether `CONN_MAX_AGE = 60` with `CONN_HEALTH_CHECKS = True` is worth it.

## 4. Transaction-mode pooling, briefly

*Concept (Supabase/PgBouncer-style poolers, inferred to apply because of port 6543):* in **transaction mode**, the pooler lends a real PostgreSQL connection to a client only for the duration of one database transaction, then gives it to someone else. Implications:

| Feature | Works? | SpendLog |
|---|---|---|
| Normal queries and `atomic()` blocks | Yes | All SpendLog usage |
| Server-side cursors (`.iterator()` on PostgreSQL) | Can break | Not used. If ever used, set `DISABLE_SERVER_SIDE_CURSORS = True` |
| Session state (`SET …`, advisory locks, `LISTEN`) | Not preserved | Not used |
| Prepared statements | Depends on pooler | psycopg2 does not use them by default |

## 5. How you would measure latency (not yet done)

No timing data exists in the repo. To get real numbers:

| What | How |
|---|---|
| Whole-request time from the browser | DevTools → Network → "Timing" tab (shows waiting/TTFB) |
| Time inside Django | A small timing middleware logging `time.perf_counter()` around `get_response` — see [10_OPTIMIZATION_AND_PERFORMANCE/07_MEASURING_QUERIES_AND_TIMING.md](../10_OPTIMIZATION_AND_PERFORMANCE/07_MEASURING_QUERIES_AND_TIMING.md) |
| Time per SQL query | `connection.queries` with `DEBUG=True` (includes `time`), or `CaptureQueriesContext` in a script |
| Connection setup cost | Compare request time with `CONN_MAX_AGE = 0` vs `60` on Render, same endpoint, many samples |

Always distinguish **local SQLite** numbers (no network) from **production** numbers (two networks). Only production numbers tell you what users feel.

## Related chapters
- [10_OPTIMIZATION_AND_PERFORMANCE/06_API_LATENCY_AND_DATABASE_LATENCY.md](../10_OPTIMIZATION_AND_PERFORMANCE/06_API_LATENCY_AND_DATABASE_LATENCY.md)
- [07_SQLITE_POSTGRESQL_AND_SUPABASE.md](07_SQLITE_POSTGRESQL_AND_SUPABASE.md)
