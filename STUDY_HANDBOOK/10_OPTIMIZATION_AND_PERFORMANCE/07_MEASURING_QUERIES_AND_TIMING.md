# 07 — Measuring Queries and Timing

> **Module:** 10 Optimization & Performance · **What exists in the repo:** query-count assertions in tests. **What does not:** timing middleware, SQL logging configuration, django-debug-toolbar, profiling output. Verified (code).

---

## 1. How SpendLog measures today: query-count tests

```python
# backend/accounts/tests.py:47-63
def count_queries(self, path):
    with CaptureQueriesContext(connection) as ctx:
        response = self.client.get(path)
    self.assertEqual(response.status_code, 200)
    return len(ctx.captured_queries)

def test_list_query_count_is_constant(self):
    for i in range(5):
        self.create_transaction(2, payer_is_user=i % 2 == 0)
    small = self.count_queries("/transactions/")

    for i in range(45):
        self.create_transaction(2, payer_is_user=i % 2 == 0)
    large = self.count_queries("/transactions/")

    self.assertEqual(small, large)
    self.assertLessEqual(large, 4)
```

| Technique | Why it is a good fit |
|---|---|
| `CaptureQueriesContext(connection)` | Records every SQL statement in the block, even with `DEBUG=False` (which tests use) |
| Compare **small vs large** data | Proves the count does not grow with rows — the signature of N+1 |
| An upper bound (`≤ 4`) | Catches extra queries that are constant but unnecessary |
| Deterministic | Same result on every machine, unlike timings |

Other forms in the suite:

| Test | Form |
|---|---|
| `test_query_count_grows_by_one_per_participant` | Asserts an exact *difference* (`ten - two == 8`) |
| `test_own_contact_validates_without_queries` | `with self.assertNumQueries(0):` |
| `ContactBalanceTests.test_query_count_is_constant`, `ProfileBalanceTests.test_query_count_is_constant` | Small vs large, `≤ 3` |

## 2. Measuring queries ad hoc

> *Illustrative example — not SpendLog code. Run from `backend/` with `USE_SUPABASE=False`.*
> ```python
> # python manage.py shell
> from django.db import connection
> from django.test.utils import CaptureQueriesContext
> from accounts.views import get_user_transactions
> from accounts.serializers import TransactionSerializer
> from django.contrib.auth.models import User
>
> user = User.objects.first()
> with CaptureQueriesContext(connection) as ctx:
>     TransactionSerializer(get_user_transactions(user), many=True).data
> print(len(ctx.captured_queries))
> for q in ctx.captured_queries:
>     print(q["time"], q["sql"][:120])
> ```

`q["time"]` is the execution time Django recorded (seconds, as a string). On local SQLite it says nothing about production.

The before/after figures in this module were produced the same way: the views from commit `423c7d1` were extracted to a scratch module and called with `APIRequestFactory` next to the current views, on one in-memory dataset.

## 3. Adding request timing (not in SpendLog)

> *Illustrative example — not SpendLog code.*
> ```python
> # backend/backend/timing.py
> import logging, time
>
> logger = logging.getLogger("timing")
>
> class RequestTimingMiddleware:
>     def __init__(self, get_response):
>         self.get_response = get_response
>
>     def __call__(self, request):
>         start = time.perf_counter()
>         response = self.get_response(request)
>         elapsed_ms = (time.perf_counter() - start) * 1000
>         response["Server-Timing"] = f"app;dur={elapsed_ms:.1f}"   # visible in DevTools → Timing
>         logger.info("%s %s %s %.1fms", request.method, request.path, response.status_code, elapsed_ms)
>         return response
> ```
> Add `"backend.timing.RequestTimingMiddleware"` near the top of `MIDDLEWARE` and a `LOGGING` config that prints the `timing` logger. The `Server-Timing` header makes the server time appear in the browser's Network → Timing panel, so you can separate server time from network time.

Counting queries in production without `DEBUG=True` needs `connection.execute_wrapper(...)` (a hook around every query) — more code, but no debug mode.

## 4. Tools you could add

| Tool | Gives you | Cost |
|---|---|---|
| `django-debug-toolbar` | Per-request SQL list, duplicates, timings (local only) | Dev dependency; HTML pages only (or with the DRF browsable API) |
| `nplusone` / `django-zeal` | Warnings/errors when an N+1 happens | Dev dependency |
| `django-silk` | Request and SQL profiling stored in the database | Heavier |
| Supabase dashboard | Slow query logs on the database side | Already available with Supabase *(not inspected)* |
| Render metrics/logs | Response times, CPU, memory | Already available on Render *(not inspected)* |

## 5. Rules for honest performance claims

1. Say **what** was measured (query count, server time, browser time).
2. Say **where** (local SQLite, staging, production) and **when**.
3. Say on **what data size**.
4. Keep "expected" and "measured" in different sentences.
5. Keep the script that produced the numbers.

## Related chapters
- [12_TESTING_AND_DEBUGGING/02_BACKEND_TEST_SUITE_WALKTHROUGH.md](../12_TESTING_AND_DEBUGGING/02_BACKEND_TEST_SUITE_WALKTHROUGH.md)
- [08_OPTIMIZATION_V1_CASE_STUDY.md](08_OPTIMIZATION_V1_CASE_STUDY.md)
