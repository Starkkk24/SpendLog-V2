# Feature 09 — Settle Net Balance (Settle Everything with a Contact)

> **Source files:** [contacts/[id]/page.tsx:249-264](../../frontend/app/%28main%29/contacts/[id]/page.tsx#L249-L264), [services/balance.ts:14-20](../../frontend/services/balance.ts#L14-L20), [views.py:383-431](../../backend/accounts/views.py#L383-L431) · **Introduced:** `c015e19` (2026-11-01)

## 1. Feature overview
One action that marks every open item with a contact — expense shares in both directions and personal loans — as fully settled, bringing the net balance to zero.

## 2. User perspective
On a contact's page with a non-zero balance: **Settle Net Balance** → dialog "Settle everything with alice?" explaining "alice pays you ₹550.00" (or "You pay alice …") and that items can still be unsettled individually from the Settled tab → **Settle** → balance shows "Settled", the Unsettled tab empties.

## 3. Why the feature exists
People usually settle up the *net* amount ("you owe me 550, done") rather than item by item. Doing it row by row would be tedious and error-prone.

## 4. Business logic
| Rule | Detail |
|---|---|
| Scope | All `contact_splits(user, contact)` and all `IndividualTransaction` of the contact with `settled_amount < amount` |
| Effect | `settled_amount = amount` for each of them |
| Atomicity | Both updates in one `transaction.atomic()` block |
| Nothing open | 400 `{"error": "Nothing to settle."}` |
| Other contacts | Untouched (`test_settle_all_leaves_other_contacts_alone`) |
| Foreign contact | 404, nothing changed (`test_settle_all_other_users_contact_returns_404`) |
| Response | `{message, settled_balance, splits_settled, individual_settled}` |

## 5. Frontend implementation
State `showSettleAll`, `settlingAll`. `handleSettleAll()` guards against double taps (`if (settlingAll) return`), calls `settleContactBalance(contactId)`, invalidates the contact's balance, the profile, transactions and every transaction detail, then closes the dialog. The **Settle Net Balance** button only renders when `data.balance !== 0`.

## 6. Backend implementation
```python
# views.py:383-431 (condensed)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def settle_contact_view(request, pk):
    user = request.user
    contact = get_object_or_404(Contact, id=pk, owner=user)

    with db_transaction.atomic():
        settled_balance = ledger_balance(contact_ledger(user, contact))

        splits_settled = contact_splits(user, contact).filter(
            settled_amount__lt=F("amount")
        ).update(settled_amount=F("amount"))

        individual_settled = IndividualTransaction.objects.filter(
            contact=contact, settled_amount__lt=F("amount")
        ).update(settled_amount=F("amount"))

        if splits_settled == 0 and individual_settled == 0:
            return Response({"error": "Nothing to settle."}, status=400)

    return Response({"message": "Balance settled successfully.", "settled_balance": settled_balance,
                     "splits_settled": splits_settled, "individual_settled": individual_settled})
```

## 7. Complete connection diagram
```mermaid
sequenceDiagram
    actor U as User
    participant P as ContactProfilePage
    participant V as settle_contact_view
    participant DB as Database
    U->>P: Settle Net Balance → Settle
    P->>V: POST /contacts/4/settle-all/
    V->>DB: SELECT contact (owner check)
    V->>DB: BEGIN
    V->>DB: SELECT splits + individual (for settled_balance)
    V->>DB: UPDATE splits SET settled_amount = amount WHERE id IN (… open …)
    V->>DB: UPDATE individual SET settled_amount = amount WHERE contact=4 AND open
    V->>DB: COMMIT
    V-->>P: 200 {settled_balance: 550.0, splits_settled: 2, individual_settled: 1}
    P->>P: invalidate 4 key families → balance 0, Unsettled tab empty
```

## 8. Detailed code walkthrough
| Line | Teaching point |
|---|---|
| `settled_balance = ledger_balance(contact_ledger(...))` | Computed **before** the updates, so the response reports what was settled |
| `.filter(settled_amount__lt=F("amount"))` | Only open items — fully settled ones are not touched (so the counts are meaningful) |
| `.update(settled_amount=F("amount"))` | One SQL `UPDATE` per table; the database copies `amount` into `settled_amount` row by row. No Python loop, no per-row `save()` |
| `.update()` returns a count | Used for the "Nothing to settle" check and the response |
| Return 400 inside `atomic()` | Leaving the `with` block normally **commits** — fine here because nothing changed when both counts are 0 |

The real SQL Django generated (captured during the audit) is in [07_DATABASE/05_DJANGO_ORM_AND_SQL.md §5](../07_DATABASE/05_DJANGO_ORM_AND_SQL.md): note how the update on a joined query becomes `WHERE id IN (subquery)`.

## 9. Data transformation
Before: alice rows — split 150/100, split 150/0, lend 500/0 → balance +550. After: all `settled_amount = amount` → balance 0; the rows move to the Settled tab with full progress bars.

## 10. Error handling
| Case | Response | UI |
|---|---|---|
| Nothing to settle (e.g. double tap) | 400 | console only; dialog stays open |
| Foreign contact | 404 | — |
| Database error mid-way | rolled back by `atomic()` | console only |

## 11. Important design decisions
| Decision | Note |
|---|---|
| Settle every item, not "record one payment" | *Inferred:* fits the "net and forget" habit; keeps per-item state consistent |
| Bulk `F()` updates | *Verified (code):* constant query count, atomic, race-safe for this operation |
| Reuse `contact_splits`/`contact_ledger` | *Known (Phase 6 refactor):* the reason the feature is ~50 lines |
| Undo is per item | The dialog says so; there is no "unsettle all" |

## 12. Interview questions
- **Beginner:** What does "net balance" mean when alice owes you for one bill and you owe her for another?
- **Intermediate:** Why use `update(settled_amount=F("amount"))` instead of looping over rows and calling `save()`?
- **Advanced:** A user settles all while, on another device, they add a new expense with the same contact. Which interleavings are possible, and is the result always consistent?

## 13. Practical exercise
Add an "Unsettle all" endpoint that only reverts items settled by the last settle-all. What extra data would you need to store? (Hint: ADR-07 — settlements have no history today.)

## 14. Related chapters
[08_CONTACT_BALANCE_AND_LEDGER.md](08_CONTACT_BALANCE_AND_LEDGER.md) · [06_SETTLE_A_SPLIT.md](06_SETTLE_A_SPLIT.md) · [04_BACKEND/08_MODELS_AND_ORM.md §3 (Q and F)](../04_BACKEND/08_MODELS_AND_ORM.md)
