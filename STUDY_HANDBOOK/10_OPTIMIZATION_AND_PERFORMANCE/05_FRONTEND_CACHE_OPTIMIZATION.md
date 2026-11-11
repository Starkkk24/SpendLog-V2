# 05 — Frontend Cache Optimization

> **Module:** 10 Optimization & Performance · **Commits:** `5bac818` (TanStack Query added), `dde5ef7` (defaults tuned), `16b79a8` (modals use `fetchQuery`) · Mechanics: [06_FRONTEND/06_TANSTACK_QUERY_AND_CACHE.md](../06_FRONTEND/06_TANSTACK_QUERY_AND_CACHE.md)

---

## 1. Before: fetch on every mount

Before `5bac818`, pages loaded data in `useEffect` with `useState` — the commented-out remains are still in [transactions/page.tsx:137-150](../../frontend/app/%28main%29/transactions/page.tsx#L137-L150):

```tsx
// async function loadTransactions() {
//     try {
//         const data = await getTransactions();
//         setTransactions(data);
//     } catch (error) {
//         console.error("Failed to load transactions:", error);
//     } finally {
//         setLoading(false);
//     }
// }
// useEffect(() => { loadTransactions(); }, []);
```

Every visit to a tab = a full request + a loading skeleton, even if you had just been there.

## 2. After: shared cache with freshness rules

| Mechanism | Saves |
|---|---|
| `staleTime: 2 min` | Revisiting a tab within 2 minutes → **0 requests**, instant render |
| `gcTime: 10 min` | Returning within 10 minutes → instant render from cache, background refresh if stale |
| Shared keys | The modals and the contacts page share `["contacts"]`; the modals and the profile share `["currentUser"]` — one request serves all |
| `queryClient.fetchQuery` in modals (`16b79a8`) | Opening the create/edit modal reuses cached contacts/user instead of refetching |
| `setQueryData` after edit | The detail view updates without a GET |
| Request de-duplication | Two components asking for the same key at once → one request (built into TanStack Query) |
| `keepPreviousData` (statement sheet) | No blank flash between filter changes |
| `FetchProgress` 250 ms delay | Cache hits do not flash a loading bar |

## 3. Tuning history

| Setting | `5bac818` (09:02) | `dde5ef7` (09:07) |
|---|---|---|
| `staleTime` | 30 s | 2 min |
| `gcTime` | 5 min | 10 min |
| `refetchOnWindowFocus` | true | true |
| `retry` | 1 | 1 |

## 4. The trade-off: freshness vs requests

| Risk | Mitigation in SpendLog |
|---|---|
| Data changed on another device appears up to 2 min late | `refetchOnWindowFocus` refreshes stale data when you return to the tab |
| Your own writes must show immediately | Every write invalidates the affected key prefixes |
| Over-invalidation | Broad prefixes (`["contactBalance"]`, `["transaction"]`) refetch more than strictly necessary — only *active* queries refetch immediately, so the cost is small |

## 5. What is not measured

The number of requests saved and the effect on perceived speed were not measured (no analytics, no timing logs). A simple way to see it: open DevTools → Network, switch between the three tabs twice within two minutes, and count requests — the second round should show none.

## Related chapters
- [06_FRONTEND/06_TANSTACK_QUERY_AND_CACHE.md](../06_FRONTEND/06_TANSTACK_QUERY_AND_CACHE.md)
- [06_API_LATENCY_AND_DATABASE_LATENCY.md](06_API_LATENCY_AND_DATABASE_LATENCY.md)
