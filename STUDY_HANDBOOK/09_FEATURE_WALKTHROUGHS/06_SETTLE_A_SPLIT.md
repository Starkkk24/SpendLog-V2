# Feature 06 — Settle a Split (Partial, Complete, Undo)

> **Source files:** [transactions/[id]/page.tsx:105-202](../../frontend/app/%28main%29/transactions/[id]/page.tsx#L105-L202), [contacts/[id]/page.tsx:155-223](../../frontend/app/%28main%29/contacts/[id]/page.tsx#L155-L223), [services/transactions.ts:4-41](../../frontend/services/transactions.ts#L4-L41), [views.py:587-732](../../backend/accounts/views.py#L587-L732)

## 1. Feature overview
Record that a participant has paid back some or all of their share of a group expense, or undo it. Available from the transaction detail page and from the contact's page.

## 2. User perspective
- On a split row: **Settle** (if unsettled) or **Unsettle** (if fully settled).
- Settle opens a sheet: "Remaining ₹50.00", an **Amount** field, **Settle Amount** and **Settle Completely**.
- After settling, the row shows "Settled" (green) or the new remaining amount; the progress bar moves; balances everywhere update.

## 3. Why the feature exists
Debts are repaid gradually and in cash, UPI, etc. outside the app. Settlement records the repayment so the balance reflects what is still owed.

## 4. Business logic
| Rule | Where |
|---|---|
| Only these splits can be settled: **you paid → a contact's share** (they repay you), or **a contact paid → your share** (you repay them) | Backend (403 otherwise); frontend `canSettle()` hides the button otherwise |
| Amount > 0 and ≤ remaining | Backend (400) |
| Already fully settled → refuse | Backend (400) |
| "Complete" sets `settled_amount = amount` | Backend |
| Unsettle resets to 0 (not "undo last payment") | Backend |
| Settled amounts are not a payment history | Model (one number) |

## 5. Frontend implementation
| Page | Handlers | Cache refresh |
|---|---|---|
| Transaction detail | `openSettleModal(splitId)`, `handleSettleAmount()`, `handleSettleCompletely()`, `handleUnsettle(splitId)` | `["transaction", id]`, `["transactions"]`, `["profileBalance"]`, `["contactBalance"]` |
| Contact page | `openSettleModal(row)`, `handleSettleAmount()`, `handleSettleCompletely()`, `handleUnsettle(row)` — each picks the split or individual service by `row.type` | `["contactBalance", id]`, `["profileBalance"]`, `["transactions"]`, `["transaction"]` |

The contact page's Settled tab always shows **Unsettle**, the Unsettled tab always shows **Settle** (a partly settled row appears on both).

`useRetained(settleSplitId)` keeps showing the right "Remaining" figure while the sheet animates closed.

## 6. Backend implementation
| URL | View | Auth | Lookup | Writes |
|---|---|---|---|---|
| `POST /transaction-splits/:split_id/settle/` | `settle_split_view` | JWT + party check (403) | `select_related` of transaction, contact, user, payers | `save(update_fields=["settled_amount"])` |
| `POST /transaction-splits/:split_id/unsettle/` | `unsettle_split_view` | same | same | `settled_amount = 0` |

## 7. Complete connection diagram
```mermaid
sequenceDiagram
    actor U as User
    participant P as Detail or Contact page
    participant S as settleSplit / settleSplitCompletely
    participant V as settle_split_view
    participant DB as accounts_transactionsplit
    participant Q as QueryClient
    U->>P: Settle → Amount 50 → Settle Amount
    P->>S: settleSplit(7, 50)
    S->>V: POST /transaction-splits/7/settle/ {"amount": 50}
    V->>DB: SELECT split + transaction + people (1 JOIN query)
    V->>V: party check → remaining = 150 − 100 = 50 → 0 < 50 ≤ 50 ✔
    V->>DB: UPDATE settled_amount = 150
    V-->>S: 200 {settled: true, remaining_amount: 0, …}
    P->>Q: invalidate 4 key families
    Q-->>P: refetch → row shows "Settled"
```

## 8. Detailed code walkthrough
The view, annotated: [04_BACKEND/04_FUNCTION_BASED_VIEWS.md §7](../04_BACKEND/04_FUNCTION_BASED_VIEWS.md).

Frontend rule mirror:

```tsx
// transactions/[id]/page.tsx:111-129
function canSettle(split: Split) {
    // Current user paid, contact owes them
    if (transaction?.payer_user !== null && split.contact !== null) return true;
    // Contact paid, current user owes them
    if (transaction?.payer_contact !== null && split.user !== null) return true;
    return false;
}
```

When a contact paid, *other* contacts' splits (debts between two of your contacts) get no button — and the backend would return 403 for them.

## 9. Data transformation
Typed `"50"` → `Number("50")` = 50 → JSON `{"amount": 50}` → `parse_amount(50)` → `Decimal(str(50))` = `Decimal("50")` → `settled_amount` 100.00 + 50 = 150.00 → response numbers → invalidation → refetched JSON (`settled_amount: "150.00"`, `remaining_amount: 0.0`, `settled: true`).

## 10. Error handling
| Case | Backend | Frontend |
|---|---|---|
| Amount > remaining | 400 "cannot exceed the remaining amount" | console only; sheet stays open |
| Amount ≤ 0 or empty (`Number("")` = 0) | 400 | console only |
| Non-numeric string, `"NaN"` or `"Infinity"` (only possible via the API) | 400 "Invalid settlement amount." (was **500** before `646b8bd`, F4) | — |
| Already settled | 400 | — (button not shown) |
| Not a party | 403 | — (button not shown) |
| Split missing | 404 | — |

## 11. Important design decisions
| Decision | Note |
|---|---|
| `settled_amount` decimal instead of a boolean | *Known:* settlement v2 (`8570b2b`) for partial repayments |
| 403 (not 404) for a foreign split | Leaks existence (S10); harmless but inconsistent with other endpoints |
| No settlement history table | ADR-07 — unsettle can only reset to zero |
| Same endpoint from two screens | One rule implementation on the backend |

## 12. Interview questions
- **Beginner:** Which splits can you settle, and why not your own share of a bill you paid?
- **Intermediate:** Why does the view use `Decimal(str(amount))` instead of `Decimal(amount)`?
- **Advanced:** Two devices settle the same split at the same moment (₹50 each, ₹50 remaining). Walk through the race; how would `select_for_update()` or an `F()`-based conditional update prevent over-settlement?

## 13. Practical exercise
Make settlement race-safe: replace the read-modify-write with
`TransactionSplit.objects.filter(id=split.id, settled_amount__lte=F("amount") - amount).update(settled_amount=F("settled_amount") + amount)` and return 400 if it updated 0 rows. Add a test.

## 14. Related chapters
[08_CONTACT_BALANCE_AND_LEDGER.md](08_CONTACT_BALANCE_AND_LEDGER.md) · [05_AUTHENTICATION_AND_SECURITY/08_USER_OWNERSHIP_AND_DATA_ISOLATION.md §2⑤](../05_AUTHENTICATION_AND_SECURITY/08_USER_OWNERSHIP_AND_DATA_ISOLATION.md) · [01_PROJECT_EVOLUTION/04_PHASE_03_TRANSACTIONS_AND_SETTLEMENT.md](../01_PROJECT_EVOLUTION/04_PHASE_03_TRANSACTIONS_AND_SETTLEMENT.md)
