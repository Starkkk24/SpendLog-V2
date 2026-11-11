# Feature 08 — Contact Balance and Ledger

> **Source files:** [contacts/[id]/page.tsx](../../frontend/app/%28main%29/contacts/[id]/page.tsx), [services/balance.ts:3-12](../../frontend/services/balance.ts#L3-L12), [views.py:236-380](../../backend/accounts/views.py#L236-L380), tests `ContactBalanceTests` in [tests.py:161](../../backend/accounts/tests.py#L161)

## 1. Feature overview
One page per contact showing the **net balance** (who owes whom, counting only unsettled amounts) and a combined **ledger** of shared-expense shares and personal loans, with Unsettled / Settled tabs, search and sort.

## 2. User perspective
- Header: contact name, search toggle, share button.
- Balance card: "+₹550.00 — alice owes you" (green), "−₹200.00 — You owe alice" (red), or "Settled". Buttons **Add Transaction** and (if non-zero) **Settle Net Balance**.
- Segmented **Unsettled / Settled** + sort. Rows grouped by day: expenses link to the transaction; personal entries show a **Personal** badge; each row has a progress bar "₹X settled of ₹Y total · ₹Z remaining" and Settle/Unsettle.

## 3. Why the feature exists
"How much does alice owe me overall?" is the question SpendLog exists to answer. The ledger shows exactly which items make up the number.

## 4. Business logic
**Which items are between you and contact C** (`contact_splits` + individual entries):

| Item | Included | Sign of `amount` |
|---|---|---|
| Split of C in a transaction **you** paid | yes | `+split.amount` (C owes you) |
| **Your** split in a transaction **C** paid | yes | `−split.amount` (you owe C) |
| Lend entry with C | yes | `+amount` |
| Borrow entry with C | yes | `−amount` |
| Splits where another contact paid | no | — |

**Balance** = Σ over rows with `remaining > 0` of `(+remaining if amount > 0 else −remaining)` — `ledger_balance()`.

**Tabs** (`?settled=`):

| Tab | Rows shown |
|---|---|
| Unsettled (`false`) | `remaining_amount > 0` |
| Settled (`true`) | `settled_amount > 0` |

A partly settled row appears in **both** tabs. The balance is always computed from **all** rows. Both rules are pinned by tests (`test_unsettled_tab_includes_unsettled_and_partial`, `test_settled_tab_includes_partial_and_full`, `test_balance_counts_only_remaining_amounts`).

## 5. Frontend implementation
| Piece | Detail |
|---|---|
| Query | `["contactBalance", contactId, showSettled]` → `getBalance` → numbers normalised in `queryFn` |
| Derived | `filteredTransactions` (note, payer, "you lent/borrowed", any of the three amounts) → `sortedTransactions` → day `groups` |
| Row amount shown | Unsettled tab: remaining; Settled tab: settled — with `+`/`−` and colour from the sign of `amount` |
| Progress | `totalAmount = \|remaining\| + settled`; `settledPercent = settled / total` |
| Writes | settle/unsettle (Feature 06), lend/borrow (Feature 07), settle-all (Feature 09) |

## 6. Backend implementation
```python
# views.py:352-380 (condensed)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def balance_view(request, pk):
    user = request.user
    contact = get_object_or_404(Contact, id=pk, owner=user)
    show_settled = request.query_params.get("settled", "false").lower() == "true"

    rows = contact_ledger(user, contact)
    if show_settled:
        transactions = [row for row in rows if row["settled_amount"] > 0]
    else:
        transactions = [row for row in rows if row["remaining_amount"] > 0]

    return Response({"contact_id": contact.id, "contact_name": contact.name,
                     "balance": ledger_balance(rows), "transactions": transactions})
```

Queries: 3 (contact, splits with their transactions, individual entries) — constant (`test_query_count_is_constant` asserts ≤ 3 with 63 rows).

## 7. Complete connection diagram
```mermaid
flowchart TD
    P["ContactProfilePage /contacts/4"] --> Q["useQuery(['contactBalance', 4, false])"]
    Q --> S["getBalance(4, false)"] --> E["GET /contacts/4/balance/?settled=false"]
    E --> V["balance_view"]
    V --> O["get_object_or_404(Contact, id=4, owner=me)"]
    V --> L["contact_ledger(me, alice)"]
    L --> CS["contact_splits(): Q(you paid ∧ alice's split) ∨ Q(alice paid ∧ your split)<br/>.select_related('transaction')"]
    L --> IT["IndividualTransaction.filter(contact=alice)"]
    L --> ROWS["rows: dicts with ± amount, sorted newest first"]
    ROWS --> TAB["filter for tab"]
    ROWS --> BAL["ledger_balance(all rows)"]
    TAB --> J["JSON"]
    BAL --> J
    J --> N["queryFn: Number() everything"] --> UI["balance card + grouped rows"]
```

## 8. Detailed code walkthrough
`contact_ledger` builds a uniform row for each kind of item ([views.py:274-328](../../backend/accounts/views.py#L274-L328)):

```python
for split in relevant_splits:
    transaction = split.transaction
    if transaction.payer_user_id == user.id:       # you paid → they owe you
        amount = split.amount
        paid_by = user.username
    else:                                          # they paid → you owe them
        amount = -split.amount
        paid_by = contact.name
    rows.append({
        "id": transaction.id, "split_id": split.id, "type": "expense",
        "amount": amount, "date": transaction.transaction_datetime,
        "paid_by": paid_by, "note": transaction.note,
        "settled_amount": split.settled_amount,
        "remaining_amount": split.amount - split.settled_amount,
        "settled": split.settled_amount == split.amount,
    })
```

Note the asymmetry: `amount` carries the **sign**, while `settled_amount` and `remaining_amount` are always **positive**. `ledger_balance` re-applies the sign from `amount` to `remaining_amount`. Then `rows.sort(key=lambda row: row["date"], reverse=True)` interleaves expenses and loans by date — in Python, not SQL.

## 9. Data transformation
DB rows → Python dicts with `Decimal` → JSON **numbers** (computed `Decimal`s become floats) → `Number()` in `queryFn` → display with `toLocaleString("en-IN")`. The positive/negative `amount` drives colour and the `+`/`−` sign; the displayed figure is `|remaining|` or `settled`.

## 10. Error handling
| Case | Response | UI |
|---|---|---|
| Foreign or unknown contact | 404 (same body for both; no data leak — tested) | "Failed to load contact." + Retry |
| `/contacts/abc` | query disabled | same error state |
| Network | — | same, Retry |
| No rows | `{"balance": 0, "transactions": []}` | "No transactions with this contact." |

## 11. Important design decisions
| Decision | Note |
|---|---|
| Compute on read; no stored balance | ADR-09 |
| Merge two models into one row format | *Known (`7b2683b` refactor):* lets balance, statement and settle-all share code |
| Filter tabs in Python, not SQL | *Known (comment + `16b79a8`):* "Each split row is read once" — one query serves both the balance and the tab |
| Partial rows in both tabs | Tested behaviour; lets you unsettle a partial payment from the Settled tab |

## 12. Interview questions
- **Beginner:** What does a positive balance mean on the contact page?
- **Intermediate:** Why is the balance computed from *all* rows while only some rows are returned?
- **Advanced:** At 50,000 rows per contact, what breaks first? Sketch a SQL-aggregation version using `Sum` and `Case/When`, and how you would still paginate the ledger.

## 13. Practical exercise
Write a test where alice paid a bill that you **and bob** shared. Assert that bob's split does not appear in alice's or bob's ledger, and that your split appears in alice's with a negative amount.

## 14. Related chapters
[07_DATABASE/03_TABLES_FIELDS_AND_RELATIONSHIPS.md §4](../07_DATABASE/03_TABLES_FIELDS_AND_RELATIONSHIPS.md) · [09_SETTLE_NET_BALANCE.md](09_SETTLE_NET_BALANCE.md) · [11_SHARE_STATEMENT.md](11_SHARE_STATEMENT.md) · [10_OPTIMIZATION_AND_PERFORMANCE/04_QUERY_OPTIMIZATION_IN_SPENDLOG.md](../10_OPTIMIZATION_AND_PERFORMANCE/04_QUERY_OPTIMIZATION_IN_SPENDLOG.md)
