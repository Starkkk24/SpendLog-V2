# Feature 05 — Edit and Delete a Transaction

> **Source files:** [transactions/[id]/page.tsx](../../frontend/app/%28main%29/transactions/[id]/page.tsx), [EditTransactionModel.tsx](../../frontend/components/transactions/EditTransactionModel.tsx), [services/transactions.ts:69-91](../../frontend/services/transactions.ts#L69-L91), [views.py:198-237](../../backend/accounts/views.py#L198-L237), [serializers.py:270-510](../../backend/accounts/serializers.py#L270-L510)

## 1. Feature overview
Change any part of a transaction — payer, total, note, date, participants, shares — while protecting money that has already been repaid. Or delete the transaction with all its splits.

## 2. User perspective
- **Edit:** pencil icon on the detail page → edit sheet pre-filled with the transaction. Settled participants show a lock and cannot be removed or changed. If anyone other than the payer has repaid anything, the total and the payer are locked with an explanatory note. Save → the detail updates immediately.
- **Delete:** trash icon → a toast "Delete this transaction and all its splits?" with a red **Delete** button → toast "Transaction deleted" → back to the list.

## 3. Why the feature exists
Mistakes happen (wrong amount, forgotten participant). But editing after repayments must not silently rewrite history — hence the settlement-aware rules added in `5f533bd`.

## 4. Business logic
| Situation | Allowed? |
|---|---|
| Change note or date | Always |
| Change total | Only if no **real** settlement (anyone except the payer) |
| Change payer | Only if no real settlement; the new payer must be in the splits |
| Remove a participant | Only if they have settled nothing |
| Change a settled participant's amount | No. UI blocks it; API returns 400 (since `646b8bd`; before that it silently ignored the change, F1) |
| Change the payer's own share | Always (it is re-auto-settled) |
| Payer change effects | Old payer becomes a normal participant (`settled_amount = 0`), or is deleted if left out of the splits (F18 fix, `646b8bd`); new payer is auto-settled |
| Splits must still sum to the total | `validate()`; total > 0, no negative shares (F20 fix, `646b8bd`) |
| Delete | Always allowed, even after settlement (F6); splits cascade |

## 5. Frontend implementation
| Piece | Detail |
|---|---|
| Open | `isEditModalOpen` on the detail page → `<EditTransactionModal transactionId onClose onUpdated>` |
| Load | `fetchQuery` for `["transaction", id]`, `["currentUser"]`, `["contacts"]` → build `form` state |
| Locks | `originalPayerKey`, `hasRealSettlement`, `isLocked(split)` — same definitions as the backend |
| Payer change | `changePayer()` resets the old payer's settlement in the form and adds the new payer if missing |
| Save | `handleSave()` → convert percentages to amounts → check cents add up → `updateTransaction(id, payload)` |
| After save | `onUpdated(response)`: `setQueryData(["transaction", id], response)` + invalidate list and balances |
| Delete | `handleDelete()` → `toast.action(...)` → `confirmDelete(id)` → `deleteTransaction` → invalidate → `router.push("/transactions")` |

## 6. Backend implementation
| Method | Path | Logic |
|---|---|---|
| PATCH | `/transactions/:id/` | `get_object_or_404(get_user_transactions(user), id=pk)` → `TransactionSerializer(instance, data, partial=True, context)` → `validate()` → `update()` (locks + reconcile, atomic) → re-fetch → 200 |
| DELETE | `/transactions/:id/` | same lookup → `delete()` (splits cascade) → 204 |

## 7. Complete connection diagram
```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant D as TransactionDetailPage
    participant E as EditTransactionModal
    participant Q as QueryClient
    participant V as transaction_detail
    participant Z as TransactionSerializer
    participant DB as Database
    U->>D: tap pencil
    D->>E: mount(transactionId)
    E->>Q: fetchQuery transaction / currentUser / contacts
    U->>E: change shares, Save
    E->>E: locks respected in UI; cents add up
    E->>V: PATCH /transactions/id/ (all fields)
    V->>Z: is_valid() → validate()
    V->>Z: save() → update()
    Z->>DB: BEGIN
    Z->>Z: real settlement? total/payer changed? settled participant removed?
    alt rule broken
        Z-->>V: ValidationError
        V-->>E: 400 {"total_amount": "…"}
        E->>U: message via apiError()
    else ok
        Z->>DB: UPDATE transaction; create/update/delete splits
        Z->>DB: COMMIT
        V->>DB: re-fetch
        V-->>E: 200 full transaction
        E->>D: onUpdated(response)
        D->>Q: setQueryData(["transaction", id]) + invalidate list & balances
        E->>D: onClose()
    end
```

## 8. Detailed code walkthrough
The backend `update()` — block by block, with eight scenarios actually run against the API — is in [04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md §4–5](../04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md). Frontend parity:

```ts
// EditTransactionModel.tsx:163-165
function isLockedSplit(split: Split, payerKey: string) {
    return split.settled_amount > 0 && keyOf(split) !== payerKey;
}
```

```ts
// EditTransactionModel.tsx:476-482 (reformatted)
// The payer's automatic self-settlement is not real settlement activity.
const hasRealSettlement = Boolean(
    transaction?.splits.some(
        (split) => Number(split.settled_amount) > 0 && keyOf(split) !== originalPayerKey
    )
);
```

These mirror `real_settlement_exists` in `update()`. The PATCH always sends **every** field (payer, total, note, date, all splits), so the backend's "fill in missing fields from the instance" branch is never used by the UI — only by direct API calls.

## 9. Data transformation
Stored `"2026-11-01T14:00:00Z"` → `dateTimeParts()` → `{date: "2026-11-01", time: "19:30"}` (local) for the inputs → `toApiDateTime("2026-11-01T19:30")` → `"2026-11-01T14:00:00.000Z"` on save. Percentages typed in the UI are converted into amounts with `amountsFromPercentages`, keeping locked shares fixed, before being sent.

## 10. Error handling
| Case | Response | UI |
|---|---|---|
| Total changed after real settlement | 400 `{"total_amount": "…"}` | Message in modal (UI also disables the field) |
| Payer changed after real settlement | 400 `{"payer": "…"}` | Message (UI disables the picker) |
| Settled participant removed | 400 `{"splits": "…"}` | Message (UI hides the remove button) |
| Splits don't sum | 400 `{"splits": ["…"]}` | Message (UI checks first) |
| Settled participant's amount changed (API only) | 400 `{"splits": "Amount for an already-settled participant cannot be changed. …"}` (was **200, change ignored**, F1) | — (UI makes the field read-only) |
| Old payer removed during payer change | 200, old payer's split deleted (was **200, old split kept**, F18) | Normal success |
| Delete fails | — | "Couldn't delete the transaction" toast |

## 11. Important design decisions
| Decision | Note |
|---|---|
| Lock rather than recompute settlements | *Known (commit `5f533bd` "settlement-aware transaction editing"):* repaid money should not be reinterpreted |
| Payer's auto-settlement excluded from "real" | *Known (code comment):* "The payer's automatic settlement does NOT count as real settlement activity." |
| `setQueryData` with the PATCH response | *Known (comment):* the response has the same shape as GET |
| Delete via a toast confirmation | *Verified (code):* `toast.action` with a destructive button |
| Delete allowed after settlement | *Not documented.* Individual entries forbid it (`ccef783`); transactions do not — inconsistent |

## 12. Interview questions
- **Beginner:** Why can the total no longer be edited once a contact has repaid part of their share?
- **Intermediate:** Why does the payer's split not count as "settlement activity"? What would break if it did?
- **Advanced:** F1 and F18 (both fixed in `646b8bd`) broke the "splits sum to total" invariant through two different code paths. The fixes closed those paths one by one. How would you guarantee the invariant regardless of code paths (database constraint, re-validation after reconcile, a test strategy)?

## 13. Practical exercise
The F1 and F18 fixes are pinned by `test_settled_participant_amount_cannot_change` and `test_old_payer_removed_on_payer_change`. Add a **safety net** on top (not implemented in SpendLog): after the reconcile step in `update()`, re-sum `instance.splits` and raise `ValidationError` if it differs from `instance.total_amount` (the `atomic()` block will roll everything back). Then temporarily undo one of the fixes on a scratch branch and confirm the safety net turns the silent corruption into a 400.

## 14. Related chapters
[04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md](../04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md) · [06_FRONTEND/06_TANSTACK_QUERY_AND_CACHE.md §6](../06_FRONTEND/06_TANSTACK_QUERY_AND_CACHE.md) · [07_DATABASE/04_KEYS_CONSTRAINTS_AND_ON_DELETE.md](../07_DATABASE/04_KEYS_CONSTRAINTS_AND_ON_DELETE.md)
