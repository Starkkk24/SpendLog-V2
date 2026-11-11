# Phase 5 — Optimization (2026-10-28 → 2026-10-29)

> **Module:** 01 Project Evolution · **Commits:** 5 (`9f8923c` … `7779a9d`) · **Status of facts:** Verified (git); query counts Verified (run)

Nine days after the first deployment, two days of work went into making the app faster. The full case study, with measured query counts, is in [10_OPTIMIZATION_AND_PERFORMANCE/08_OPTIMIZATION_V1_CASE_STUDY.md](../10_OPTIMIZATION_AND_PERFORMANCE/08_OPTIMIZATION_V1_CASE_STUDY.md). This chapter places it in the timeline.

## 1. What was built

| Date | Commit | Layer | Change |
|---|---|---|---|
| 10-28 00:48 | `9f8923c` | Backend + Axios | `select_related` in `profile_balance_view`; Supabase default port `5432` → `6543`; refresh de-duplication with a shared `refreshPromise`; `typeof window` guard in the request interceptor |
| 10-28 09:02 | `5bac818` | Frontend | TanStack Query added: `app/providers.tsx`, `useQuery` on contacts, contact detail, dashboard, profile, transaction detail and transaction list pages |
| 10-28 09:07 | `dde5ef7` | Frontend | Query defaults tuned (two lines in `providers.tsx`) |
| 10-29 00:50 | `16b79a8` | Backend + tests | `get_user_transactions()` with `select_related` + `prefetch_related`; re-fetch after create/update; `owner_id` comparisons; single-pass `balance_view`; **539 lines of tests** asserting query counts; modals switched to `queryClient.fetchQuery` so they reuse cached contacts and user |
| 10-29 01:16 | `7779a9d` | Settings | `RENDER_EXTERNAL_HOSTNAME` appended to `ALLOWED_HOSTS` — the first explicit evidence of Render hosting |

## 2. Reading the order of commits

The sequence tells a story *(inferred from timestamps and contents)*:

1. Deployment to Render + Supabase (Phase 4) adds real network distance between Django and the database. Every query now costs a round trip over the internet instead of a local file read.
2. The first fix (`9f8923c`) attacks the obvious backend hot spot and the connection port.
3. The same morning, client-side caching (`5bac818`) cuts the number of requests the browser makes at all.
4. The next night (`16b79a8`), a systematic pass removes N+1 patterns everywhere and adds tests so they cannot come back.

## 3. Measured effect on the transaction list

Measured during this handbook's audit by running the old and new querysets side by side on an in-memory SQLite database (3 splits per transaction). These are **local query counts**, not production timings:

| Transactions in the list | Old: `.prefetch_related("splits")` only | New: `get_user_transactions()` |
|---|---|---|
| 10 | 42 queries | 4 queries |
| 50 | 202 queries | 4 queries |

The old count grows as `4 × N + 2`; the new one is constant. On a remote database each saved query is a saved network round trip, which is why this mattered after deployment.

## 4. Concepts this phase introduced

| Concept | Where to study it |
|---|---|
| N+1 queries | [10_OPTIMIZATION_AND_PERFORMANCE/02_N_PLUS_ONE_QUERY_PROBLEM.md](../10_OPTIMIZATION_AND_PERFORMANCE/02_N_PLUS_ONE_QUERY_PROBLEM.md) |
| `select_related` vs `prefetch_related` | [10_OPTIMIZATION_AND_PERFORMANCE/03_SELECT_RELATED_AND_PREFETCH_RELATED.md](../10_OPTIMIZATION_AND_PERFORMANCE/03_SELECT_RELATED_AND_PREFETCH_RELATED.md) |
| Query-count regression tests | [12_TESTING_AND_DEBUGGING/02_BACKEND_TEST_SUITE_WALKTHROUGH.md](../12_TESTING_AND_DEBUGGING/02_BACKEND_TEST_SUITE_WALKTHROUGH.md) |
| TanStack Query cache, stale time, invalidation | [06_FRONTEND/06_TANSTACK_QUERY_AND_CACHE.md](../06_FRONTEND/06_TANSTACK_QUERY_AND_CACHE.md) |
| Connection pooling and latency | [07_DATABASE/08_DATABASE_CONNECTION_AND_LATENCY.md](../07_DATABASE/08_DATABASE_CONNECTION_AND_LATENCY.md) |

Previous: [Phase 4](05_PHASE_04_UI_PWA_AND_DEPLOYMENT.md) · Next: [Phase 6](07_PHASE_06_SHARING_AND_SESSION_HARDENING.md)
