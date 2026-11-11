# Feature 04 — View, Search and Sort Transactions

> **Source files:** [transactions/page.tsx](../../frontend/app/%28main%29/transactions/page.tsx), [transactions/[id]/page.tsx](../../frontend/app/%28main%29/transactions/[id]/page.tsx), [services/transactions.ts:43-51](../../frontend/services/transactions.ts#L43-L51), [views.py:141-234](../../backend/accounts/views.py#L141-L234), [serializers.py:40-116](../../backend/accounts/serializers.py#L40-L116)

## 1. Feature overview
A day-grouped list of every transaction you paid or one of your contacts paid, with free-text search and four sort orders; tapping a row opens a detail view with the settlement progress and each participant's share.

## 2. User perspective
- **List:** sections headed "01 Nov", rows with a ₹ badge, note (or "Untitled transaction"), time · "3 participants", amount. Search box "Search by note, amount or person…". **Sort** button: Newest first, Oldest first, Amount high → low, low → high.
- **Detail:** note, date/time, total, a green progress bar "₹X settled / ₹Y remaining", **Paid by**, then one row per split with Settled/Unsettled status and a Settle/Unsettle button where allowed. Pencil (edit) and trash (delete) in the header.

## 3. Why the feature exists
To find past expenses quickly and see, per bill, who still owes what.

## 4. Business logic
| Rule | Where |
|---|---|
| Visible transactions: you paid, or your contact paid | `get_user_transactions(user)` |
| Grouping by local calendar day | Client (`toLocaleDateString("en-IN")`) |
| Search fields: note; total ignoring ₹, commas, spaces; payer and participant names; your own entries match "you" | Client |
| Sort: date or `Number(total_amount)` | Client |
| Settled = `settled_amount == amount`; remaining = `amount − settled_amount` | Serializer |

## 5. Frontend implementation
| List page | |
|---|---|
| Query | `useQuery<Transaction[]>(["transactions"])` |
| State | `sortBy`, `showSort`, `searchQuery`, `showCreateTransaction` |
| Derived (each render) | `query` → `filteredTransactions` → `sortedTransactions` → `groups` |
| Navigation | `router.push("/transactions/<id>")` from a row `<button>` |

| Detail page | |
|---|---|
| Query | `useQuery<Transaction>(["transaction", id], { enabled: id is a positive integer })` |
| Derived | `settledTotal`, `remainingTotal`, `settledPercent` from the splits |
| `canSettle(split)` | Show Settle/Unsettle only on splits that create a debt between you and a contact |

## 6. Backend implementation
| URL | View | Queries |
|---|---|---|
| `GET /transactions/` | `transaction_list` | 4, constant |
| `GET /transactions/:id/` | `transaction_detail` → `get_object_or_404(get_user_transactions(user), id=pk)` | 4, constant |

## 7. Complete connection diagram
```mermaid
flowchart LR
    T["Transactions tab"] --> Q1["useQuery(['transactions'])"] --> S1["getTransactions()"] --> E1["GET /transactions/"] --> V1["transaction_list"] --> H["get_user_transactions()<br/>select_related + prefetch_related"] --> DB[("transaction, split,<br/>auth_user, contact")]
    V1 --> Z["TransactionSerializer(many=True)"]
    Z --> R1["JSON list"] --> F["filter → sort → group by day"] --> UI["Day sections"]
    UI -- "tap row" --> D["/transactions/:id"] --> Q2["useQuery(['transaction', id])"] --> E2["GET /transactions/:id/"] --> V2["transaction_detail"] --> H
```

## 8. Detailed code walkthrough
**Search** ([transactions/page.tsx:89-113](../../frontend/app/%28main%29/transactions/page.tsx#L89-L113)):

```tsx
const query = searchQuery.trim().toLowerCase();
const amountQuery = query.replace(/[₹,\s]/g, "");

const filteredTransactions = query
    ? transactions.filter((transaction) => {
        if (transaction.note.toLowerCase().includes(query)) return true;
        if (amountQuery && transaction.total_amount.includes(amountQuery)) return true;
        const names = [
            transaction.payer_user !== null ? "you" : transaction.payer_contact_name,
            ...transaction.splits.map((split) => split.user !== null ? "you" : split.contact_name),
        ];
        return names.some((name) => name?.toLowerCase().includes(query));
    })
    : transactions;
```

| Detail | Why |
|---|---|
| `amountQuery` strips `₹`, commas, spaces | "₹1,200" finds `"1200.00"` |
| `total_amount.includes(...)` | Works because `total_amount` arrives as a **string** (`"1200.00"`) |
| Your entries are named "you" | Your username is not in the transaction rows' contact names; typing "you" finds bills you paid or shared |

**Day grouping** ([transactions/page.tsx:161-208](../../frontend/app/%28main%29/transactions/page.tsx#L161-L208)): walks the *sorted* list and starts a new group whenever the day label changes. With "Amount: high → low", the same day can appear in several groups — they are consecutive runs, not a calendar. (The React `key` uses day + first id to stay unique.)

**Detail progress bar** ([transactions/[id]/page.tsx:244-262](../../frontend/app/%28main%29/transactions/[id]/page.tsx#L244-L262)) sums `settled_amount` and `remaining_amount` over **all** splits, including the payer's auto-settled share. So a fresh ₹450 bill you paid three ways starts at "₹150 settled" (your own share), not ₹0.

## 9. Data transformation
JSON from the serializer → typed as `Transaction[]` (local type) → amounts converted with `Number()` for sorting and display → `toLocaleString("en-IN", { minimumFractionDigits: 2 })` → "₹1,200.00".

## 10. Error handling
| Case | UI |
|---|---|
| List fails | "Failed to load transactions" + Retry (`refetch`) |
| Detail id not yours / missing | 404 → "Transaction not found" + Back + Try again |
| `/transactions/abc` | Query disabled → "Transaction not found" (no request) |
| Search with no results | "No transactions found." |

## 11. Important design decisions
| Decision | Note |
|---|---|
| Search and sort in the browser | *Inferred:* the whole list is already loaded; no pagination exists. Will not scale to thousands of rows |
| No server ordering | F12 — the client always sorts |
| Detail page shows settlement per split | *Verified (git):* added with settlement v1/v2 |

## 12. Interview questions
- **Beginner:** Where does the search happen — frontend or backend? Why?
- **Intermediate:** Why does the list endpoint need `select_related` and `prefetch_related`? What happens to the query count without them?
- **Advanced:** Design server-side pagination and search for `/transactions/`. How would TanStack Query keys and the day grouping change?

## 13. Practical exercise
Add `order_by("-transaction_datetime", "-created_at")` to `get_user_transactions` and a test that asserts the list is newest first. Check that the existing query-count tests still pass.

## 14. Related chapters
[10_OPTIMIZATION_AND_PERFORMANCE/02_N_PLUS_ONE_QUERY_PROBLEM.md](../10_OPTIMIZATION_AND_PERFORMANCE/02_N_PLUS_ONE_QUERY_PROBLEM.md) · [06_SETTLE_A_SPLIT.md](06_SETTLE_A_SPLIT.md) · [05_EDIT_AND_DELETE_TRANSACTION.md](05_EDIT_AND_DELETE_TRANSACTION.md)
