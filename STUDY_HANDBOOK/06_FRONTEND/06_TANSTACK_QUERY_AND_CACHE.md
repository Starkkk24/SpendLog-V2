# 06 — TanStack Query and the Cache

> **Module:** 06 Frontend · **Library:** `@tanstack/react-query` ^5.105 · **Source files:** [app/providers.tsx](../../frontend/app/providers.tsx), every page under `app/(main)`, both transaction modals, `ShareStatementSheet`, `FetchProgress` · **Read time:** 45 minutes

---

## 1. Server state vs client state

| Client state | Server state |
|---|---|
| Lives only in the browser | Lives in the database; the browser holds a **copy** |
| e.g. "is the sort sheet open?", "what is typed in search?" | e.g. contacts, balances, transactions |
| Always correct | Can be **stale** — someone (you, on another tab or device) may have changed it |
| `useState` | needs fetching, caching, refetching, error and loading tracking |

TanStack Query manages **server state**. It does *not* manage SpendLog's UI state, its tokens, or its toasts.

## 2. The pieces

```mermaid
flowchart LR
    subgraph Browser tab
        QC["QueryClient<br/>(one per tab, created in providers.tsx)"]
        Cache[("Query cache<br/>key → {data, status, updatedAt}")]
        QC --- Cache
        P1["useQuery(['contacts'])"] --> QC
        P2["useQuery(['transaction', 12])"] --> QC
        M["writes: service call → invalidateQueries / setQueryData"] --> QC
        F["useIsFetching() — FetchProgress"] --> QC
    end
    QC -- "queryFn() when needed" --> S["services/*.ts → Axios → Django"]
```

## 3. Global defaults

```ts
// app/providers.tsx
new QueryClient({
    defaultOptions: {
        queries: {
            staleTime: 2 * 60 * 1000, // 2 minutes
            gcTime: 10 * 60 * 1000,   // 10 minutes
            refetchOnWindowFocus: true,
            retry: 1,
        },
    },
})
```

| Option | Meaning | Effect in SpendLog |
|---|---|---|
| `staleTime: 2 min` | Data younger than this is **fresh**: reused without any request | Hopping between tabs within 2 minutes costs no API calls |
| `gcTime: 10 min` | After the last component using a key unmounts, keep its data this long, then garbage-collect it | Coming back to a contact within 10 minutes shows data instantly (and refetches in the background if stale) |
| `refetchOnWindowFocus: true` | When the tab regains focus, refetch **stale** active queries | Switching back from WhatsApp updates balances (if older than 2 min) |
| `retry: 1` | On error, retry once before showing the error state | A one-off network blip is hidden |

`dde5ef7` ("perf: optimize TanStack Query caching and refetching", five minutes after caching was introduced) raised `staleTime` from **30 seconds to 2 minutes** and `gcTime` from **5 to 10 minutes** (Verified (git)). Fewer refetches, at the price of data that may be up to 2 minutes old when nothing invalidates it.

## 4. Every query key in SpendLog

| Key | `queryFn` | Component | Options | Notes |
|---|---|---|---|---|
| `["contacts"]` | `getContacts` | contacts page | — | Also read with `fetchQuery` by both modals |
| `["transactions"]` | `getTransactions` | transactions page | — | |
| `["transaction", id]` | `getTransaction(id)` | detail page | `enabled: Number.isInteger(id) && id > 0` | Written with `setQueryData` after editing; read with `fetchQuery` by the edit modal |
| `["contactBalance", id, showSettled]` | `getBalance` + `Number()` conversion | contact page | `enabled: Number.isFinite(id) && id > 0` | Each tab (`false`/`true`) is its own cache entry |
| `["contactBalance", id, "statement", status, from, to]` | `getStatement` + conversion | `ShareStatementSheet` | `enabled: open && !rangeInvalid`, `placeholderData: keepPreviousData` | Nested under `contactBalance` on purpose |
| `["profileBalance"]` | `getProfileBalance` | profile page | — | |
| `["currentUser"]` | `getCurrentUser` | profile page | — | Also `fetchQuery` in modals |
| `["protectedData"]` | `getProtectedData` | legacy dashboard | — | Same endpoint as `currentUser` |

**Key design rule:** a key must contain every variable the `queryFn` depends on. `["contactBalance", contactId, showSettled]` includes `showSettled` because `getBalance(contactId, showSettled)` uses it; toggling the tab therefore switches to a different cache entry rather than showing the wrong tab's rows.

## 5. `useQuery` in practice

```tsx
// app/(main)/contacts/[id]/page.tsx:95-119
const {
    data,
    isPending: loading,
    refetch: loadBalance,
    isError,
} = useQuery<BalanceData>({
    queryKey: ["contactBalance", contactId, showSettled],
    queryFn: async () => {
        const response = await getBalance(contactId, showSettled);
        return {
            ...response,
            balance: Number(response.balance),
            transactions: response.transactions.map((transaction: Transaction) => ({
                ...transaction,
                amount: Number(transaction.amount),
                remaining_amount: Number(transaction.remaining_amount),
                settled_amount: Number(transaction.settled_amount),
            })),
        };
    },
    enabled: Number.isFinite(contactId) && contactId > 0,
});
```

| Returned value | Meaning | Used for |
|---|---|---|
| `data` | Last successful result (or `undefined`) | rendering |
| `isPending` | No data yet (first load) | skeletons |
| `isError` / `error` | Last attempt failed (after retries) | error state with a Retry button |
| `isFetching` | A request is in flight (including background refetches) | (`FetchProgress` uses the global `useIsFetching()`) |
| `refetch` | Force a refetch now | Retry buttons |

The `queryFn` normalises numbers *once*, so the rest of the page can do arithmetic safely — a good pattern (TanStack's `select` option is an alternative).

### The status timeline of one query

```mermaid
stateDiagram-v2
    [*] --> pending: first mount, no cache
    pending --> success_fresh: data arrives
    pending --> error: fails twice (retry: 1)
    success_fresh --> success_stale: 2 minutes pass
    success_stale --> fetching_background: mount / focus / invalidate
    fetching_background --> success_fresh: new data
    success_fresh --> fetching_background: invalidateQueries
    success_stale --> inactive: component unmounts
    inactive --> [*]: 10 minutes (gcTime)
```

## 6. Writes: invalidate, don't mutate

SpendLog never uses `useMutation`. Every write follows this pattern:

```tsx
// app/(main)/contacts/page.tsx:59-81 (condensed)
async function handleCreate(event) {
    event.preventDefault();
    ...
    setSubmitting(true);
    try {
        await createContact(name.trim());                                  // 1. call the service
        await queryClient.invalidateQueries({ queryKey: ["contacts"] });   // 2. mark stale + refetch active
        setName("");
    } catch (error) {
        console.error("Failed to create contact:", error);
    } finally {
        setSubmitting(false);                                              // 3. own loading flag
    }
}
```

`invalidateQueries({ queryKey })`:
1. marks every cached query **whose key starts with** `queryKey` as stale,
2. immediately refetches those that are currently rendered (active),
3. returns a promise that resolves when those refetches finish.

### Prefix matching is the key idea

| Call | Matches |
|---|---|
| `invalidateQueries({ queryKey: ["contactBalance"] })` | every contact's balance, both tabs, and every statement |
| `invalidateQueries({ queryKey: ["contactBalance", 4] })` | contact 4 only (both tabs + statements) |
| `invalidateQueries({ queryKey: ["transaction"] })` | every cached transaction detail |
| `invalidateQueries({ queryKey: ["transactions"] })` | only the list (`"transactions"` ≠ `"transaction"`) |

### What each write invalidates

| Write | Where | Keys invalidated |
|---|---|---|
| Create / rename / delete contact | contacts page | `["contacts"]` |
| Create contact inline | both modals | `["contacts"]` |
| Create transaction | transactions page `onCreated` (not awaited) | `["transactions"]`, `["profileBalance"]`, `["contactBalance"]` |
| Edit transaction | detail page `onUpdated` | `setQueryData(["transaction", id], response)` + the three above |
| Delete transaction | detail page | the three above |
| Settle / unsettle split | detail page | `["transaction", id]` + the three above |
| Settle, unsettle, lend/borrow, delete individual, settle-all | contact page | `["contactBalance", id]`, `["profileBalance"]`, `["transactions"]`, `["transaction"]` |
| Logout | profile page | `queryClient.clear()` — everything |

### `setQueryData` — the one manual cache write

```tsx
// app/(main)/transactions/[id]/page.tsx:486-494
onUpdated={async (updatedTransaction) => {
    // The PATCH response is the same serialized transaction
    // the GET returns, so cache it instead of refetching.
    queryClient.setQueryData(["transaction", transactionId], updatedTransaction);
    await invalidateFinancialData();
}}
```

This works only because the backend re-fetches with `get_user_transactions()` and returns the **same shape** as `GET /transactions/:id/` — a nice example of frontend and backend design supporting each other.

### `fetchQuery` — reading the cache imperatively

```tsx
// components/transactions/CreateTransactionModal.tsx (loadData, condensed)
const [currentUser, userContacts] = await Promise.all([
    queryClient.fetchQuery({ queryKey: ["currentUser"], queryFn: getCurrentUser }),
    queryClient.fetchQuery({ queryKey: ["contacts"], queryFn: getContacts }),
]);
setUser(currentUser);
setContacts(userContacts);
```

`fetchQuery` returns cached data if it is fresh, otherwise fetches and caches it. The modals copy the result into local state because they then *edit* the list (adding inline-created contacts).

## 7. `placeholderData: keepPreviousData`

In `ShareStatementSheet`, changing a filter creates a new key. Without help, `data` would become `undefined` while the new statement loads, blanking the preview. `keepPreviousData` keeps showing the old preview until the new data arrives.

## 8. Known cache gaps

| Gap | Effect |
|---|---|
| Renaming a contact only invalidates `["contacts"]` | Cached transactions/balances show the old name until they refetch (≤ 2 min of staleness, or the next invalidation) |
| Create invalidation is fire-and-forget | If the refetch fails, the list stays stale silently (the error is only logged) |
| No optimistic updates | Every write waits for the server and then a refetch — simple and safe, slightly slower to feel |
| Cache lives in memory | A full reload starts empty; there is no persisted cache (deliberately — see the PWA chapter) |

## 9. Devtools

`<ReactQueryDevtools initialIsOpen={false} />` adds a floating button in development. It lists every key, its status (fresh/stale/fetching/inactive), its data, and lets you invalidate or refetch by hand.

> **Try it (milestone M6):** open `/contacts`, open the devtools, watch `["contacts"]` turn from *fresh* to *stale* after 2 minutes; then create a contact and watch it refetch.

## Check yourself
1. What is the difference between `staleTime` and `gcTime`?
2. Why does the contact page's key include `showSettled`?
3. Which keys does `invalidateQueries({ queryKey: ["contactBalance"] })` refresh?
4. Why can the edit modal use `setQueryData` safely?
5. What does `queryClient.clear()` protect against?

## Related chapters
- [10_OPTIMIZATION_AND_PERFORMANCE/05_FRONTEND_CACHE_OPTIMIZATION.md](../10_OPTIMIZATION_AND_PERFORMANCE/05_FRONTEND_CACHE_OPTIMIZATION.md)
- [02_SYSTEM_ARCHITECTURE/07_DATA_FLOW_ARCHITECTURE.md §4](../02_SYSTEM_ARCHITECTURE/07_DATA_FLOW_ARCHITECTURE.md)
