# 07 — Optimization Questions

> **Module:** 13 Interview Preparation · Story version: [10_OPTIMIZATION_AND_PERFORMANCE/08_OPTIMIZATION_V1_CASE_STUDY.md §10](../10_OPTIMIZATION_AND_PERFORMANCE/08_OPTIMIZATION_V1_CASE_STUDY.md)

---

### Beginner

**Q1. What is the N+1 query problem?**
One query for a list, then one more per row for related data. SpendLog's old transaction list ran 4 queries per transaction plus 2 — 202 queries for 50 transactions.

**Q2. `select_related` vs `prefetch_related`?**
`select_related` joins single foreign keys into the same query; `prefetch_related` runs one extra query per relation for collections (and relations through them). SpendLog uses `select_related("payer_user", "payer_contact")` and `prefetch_related("splits__user", "splits__contact")`.

**Q3. What does TanStack Query do for performance?**
Caches server data by key: within `staleTime` (2 min) no request at all; after that, cached data shows instantly while it refetches in the background.

### Intermediate

**Q4. How did you measure the improvement?**
By counting SQL queries with `CaptureQueriesContext`. For the handbook I ran the pre-optimization views (commit `423c7d1`) and the current ones on the same in-memory dataset: list 202 → 4, detail 10 → 4, balance 109 → 3, profile 164 → 2, with identical balance results. These are local query counts, not production timings.

**Q5. How do you stop the problem coming back?**
Tests that compare query counts on small and large datasets and assert an upper bound — e.g. 5 vs 50 transactions must give the same count, ≤ 4.

**Q6. Why does `owner_id != user.id` matter?**
`contact.owner` loads the `User` from the database; `contact.owner_id` is already in the row. In validation loops that saves a query per participant; one test asserts validation runs zero queries.

**Q7. Why re-fetch after create/update?**
The saved instance has no (or stale) prefetched relations; serializing it would trigger per-split queries or return outdated splits. Re-fetching costs a constant 4 queries and matches the GET shape exactly — which also lets the frontend `setQueryData` with the response.

### Advanced

**Q8. Why does query count matter more in production than locally?**
Locally SQLite is in-process; production queries cross the network from Render to Supabase. Each query costs at least one round trip, so total time scales with the number of queries more than with their complexity.

**Q9. What would you optimize next, and how would you verify it?**
Add timing (a middleware with a `Server-Timing` header), measure p50/p95 in production after warm-up, then: pagination for `/transactions/`; SQL aggregation for balances; try `CONN_MAX_AGE = 60` with `CONN_HEALTH_CHECKS`. Only keep changes that measurably help.

**Q10. What are the trade-offs of a longer `staleTime`?**
Fewer requests and instant screens, but changes from another device can appear up to 2 minutes late — mitigated by `refetchOnWindowFocus` and by invalidating on every local write.

**Q11. When is `prefetch_related` worse than `select_related`?**
For a single forward FK, prefetching costs an extra round trip where a join would not. Conversely, `select_related` across a one-to-many would duplicate parent rows — that is why Django only allows it on forward single-valued relations.

## Related chapters
- [10_OPTIMIZATION_AND_PERFORMANCE](../10_OPTIMIZATION_AND_PERFORMANCE/01_PERFORMANCE_OVERVIEW.md)
