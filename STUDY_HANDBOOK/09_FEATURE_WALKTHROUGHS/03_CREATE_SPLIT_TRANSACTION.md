# Feature 03 — Create a Split Transaction

> **Source files:** [transactions/page.tsx](../../frontend/app/%28main%29/transactions/page.tsx), [CreateTransactionModal.tsx](../../frontend/components/transactions/CreateTransactionModal.tsx), [AmountKeypad.tsx](../../frontend/components/ui/AmountKeypad.tsx), [lib/datetime.ts](../../frontend/lib/datetime.ts), [services/transactions.ts:53-67](../../frontend/services/transactions.ts#L53-L67), [views.py:144-196](../../backend/accounts/views.py#L144-L196), [serializers.py:81-268](../../backend/accounts/serializers.py#L81-L268)

## 1. Feature overview
Record a shared expense: who paid (you or a contact), the total, a note, when it happened, who shares it, and each person's share — split equally, by amount or by percentage. The backend validates every rule and stores the transaction and its splits atomically, auto-settling the payer's own share.

## 2. User perspective
1. On **Transactions**, tap the **Create transaction** button (FAB).
2. A full-height sheet opens: **Paid by** dropdown (ME, your contacts, "+ New contact"), a big ₹ amount driven by a **calculator keypad** (`450+120` works), note, date and time (defaulting to now).
3. Choose **splitties** (participants). You are included by default.
4. Open the split sheet: **Equal**, **Amount** or **Percentage**. In Amount/Percentage mode, editing one person rebalances the others automatically.
5. Confirm. The modal closes immediately; the list refreshes in the background.

## 3. Why the feature exists
This is SpendLog's core: one record of a bill, broken into shares, so balances can be computed per person without manual arithmetic.

## 4. Business logic
| Rule | Client | Server |
|---|---|---|
| Date and time chosen | toast | `DateTimeField` required |
| Total > 0 and a valid expression | toast | `DecimalField` + `validate()`: `total_amount <= 0` → 400 (since `646b8bd`) |
| At least one participant | toast | (payer must be a participant) |
| Every split amount is a valid, non-negative expression (0 allowed) | toast | `DecimalField` + `validate()`: any `amount < 0` → 400 (since `646b8bd`; F20) |
| Σ splits = total (± 0.005 on the client) | toast | exact `Decimal` equality |
| Percentages total 100 (percentage mode) | blocks submit | (server only sees amounts) |
| Exactly one payer | single dropdown | `validate()` |
| Payer is you or your contact | only those offered | `validate()` |
| Participants are you or your contacts, no duplicates | only those offered | `validate()` |
| **Payer must be a participant** | **not checked** (F8) | `validate()` → 400 |
| Payer's split is auto-settled | — | `create()` |
| Transaction + splits saved together or not at all | — | `transaction.atomic()` |

## 5. Frontend implementation
| Piece | Detail |
|---|---|
| Opening | `TransactionsPage` keeps `showCreateTransaction`; renders `<CreateTransactionModal>` only when true (fresh state each time) |
| Initial data | `loadData()` uses `queryClient.fetchQuery` for `["currentUser"]` and `["contacts"]` (served from cache when fresh) |
| Key state | `payerType`, `payerContactId`, `amount` (expression string), `note`, `date`, `time`, `participants[]` (`{type, id, name, amount, percentage}`), `splitMode`, `manualAmountKeys`, `manualPercentageKeys`, `creating` |
| Derived | `transactionTotal`, `assignedTotal`, `remaining`, `totalPercentage`, `amountsMatch` |
| Writes | `createContact` (inline), `createTransaction` |
| After success | `await onCreated()` (the page's `onCreated` starts invalidations without waiting) → `onClose()` |

## 6. Backend implementation
| Step | Code |
|---|---|
| URL | `path("transactions/", transaction_list)` |
| Auth | `@permission_classes([IsAuthenticated])` |
| Validation | `TransactionSerializer(data=request.data, context={"request": request}).is_valid()` → nested `TransactionSplitSerializer` per split → `validate()` |
| Save | `create()`: `atomic()` → `Transaction.objects.create` → `TransactionSplit.objects.bulk_create` (payer pre-settled) |
| Response | Re-fetch via `get_user_transactions(user).get(id=…)` → 201 with the full transaction |

## 7. Complete connection diagram
```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant L as TransactionsPage
    participant M as CreateTransactionModal
    participant Q as QueryClient
    participant S as createTransaction()
    participant V as transaction_list (POST)
    participant Z as TransactionSerializer
    participant DB as Database
    U->>L: tap FAB
    L->>M: mount
    M->>Q: fetchQuery currentUser, contacts
    Q-->>M: cached or fetched
    U->>M: payer, keypad "450", note, people, Equal
    M->>M: splitIntoEqualAmounts(450, 3) → 150.00 ×3
    U->>M: confirm
    M->>M: client checks (date, total, participants, amounts match)
    M->>S: payload (strings, ISO date)
    S->>V: POST /transactions/ + Bearer
    V->>Z: is_valid()
    Z->>DB: PK lookups for each user/contact id
    Z->>Z: validate(): payer, ownership, duplicates, payer in splits, Σ = total
    V->>Z: save() → create()
    Z->>DB: BEGIN · INSERT transaction · INSERT splits (bulk) · COMMIT
    V->>DB: re-fetch (4 queries)
    V-->>S: 201 transaction JSON
    S-->>M: data
    M->>L: onCreated()
    L->>Q: invalidate transactions, profileBalance, contactBalance (background)
    M->>L: onClose()
    Q-->>L: refetched list appears
```

## 8. Detailed code walkthrough
- **Expression evaluation and exact equal splits** (`evaluateExpression`, `splitIntoEqualAmounts`): [06_FRONTEND/07_FORMS_AND_VALIDATION.md §3](../06_FRONTEND/07_FORMS_AND_VALIDATION.md)
- **Auto-rebalancing in Amount mode** — `updateParticipantAmount(type, id, value)` ([CreateTransactionModal.tsx:874](../../frontend/components/transactions/CreateTransactionModal.tsx#L874)):
  1. Marks the edited person as *manual* (`manualAmountKeys`).
  2. Converts everything to paise.
  3. Keeps manual people's amounts; spreads `total − (edited + other manual)` evenly over the *non-manual* people; if none remain, adjusts the last other person.
  4. Distributes the leftover paise one by one so the sum is exact.
  Example: total ₹300, three people, you type 150 for alice → bob and you get 75.00 each. Then type 100 for bob → only you are automatic → you get 50.00.
- **Validation and atomic creation on the backend**: [04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md §2–3](../04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md)

## 9. Data transformation
| Layer | Example (you paid ₹450, three-way equal) |
|---|---|
| Keypad | `"450"` |
| Participants state | `[{type:"user",id:1,amount:"150.00"}, {type:"contact",id:4,amount:"150.00"}, {type:"contact",id:7,amount:"150.00"}]` |
| Payload | `{payer_user: 1, payer_contact: null, total_amount: "450.00", note: "Dinner", transaction_datetime: "2026-11-01T14:00:00.000Z", splits: [{user:1, contact:null, amount:"150.00"}, …]}` |
| `validated_data` | `payer_user=<User 1>`, `total_amount=Decimal("450.00")`, `splits=[{"user": <User 1>, "contact": None, "amount": Decimal("150.00")}, …]` |
| Rows | 1 transaction + 3 splits; split for user 1 has `settled_amount = 150.00` |
| Response | `remaining_amount: 300.0` (others owe you ₹300) |

## 10. Error handling
| Case | Where caught | User sees |
|---|---|---|
| Missing date/time, zero total, no participants, invalid expressions, sums mismatch | Client | Toast |
| Contact payer not among participants (F8) | Server 400 `{"splits": ["The payer must appear exactly once in the splits."]}` | **Nothing** — logged to console; button stops spinning |
| Foreign contact id (tampered request) | Server 400 | Nothing (console) |
| Network/5xx | Axios rejection | Nothing (console) |

## 11. Important design decisions
| Decision | Note |
|---|---|
| Expression input via a custom keypad | *Inferred:* split bills often arrive as sums ("dinner 1200 + taxi 300") |
| Paise-integer arithmetic for splits | *Verified (code):* avoids float rounding that the backend's exact check would reject |
| Payer auto-settled | ADR-08 in [08_ARCHITECTURAL_DECISIONS.md](../02_SYSTEM_ARCHITECTURE/08_ARCHITECTURAL_DECISIONS.md) |
| Re-fetch after create | *Known (comment, commit `16b79a8`):* constant query count, identical shape to GET |
| Fire-and-forget invalidation | *Known (comment):* "so the modal can close as soon as the POST succeeds" |
| Modal instead of a page | *Verified (git):* `/transactions/new` was replaced three days after it was written |

## 12. Interview questions
- **Beginner:** Why does SpendLog send amounts as strings like `"150.00"`?
- **Intermediate:** Why are the transaction and its splits created inside `transaction.atomic()`? What would happen without it if the split insert failed?
- **Advanced:** The client and the server both validate the sums. Why keep both? What subtle differences exist between them (tolerance, Decimal vs float, percentage mode)?

## 13. Practical exercise
Fix F8 in the create modal: when the payer is a contact, automatically add them to `participants` (like `changePayer` in the edit modal does), and show `toast.error(apiError(error.response?.data))` for server errors. Test by choosing a contact payer who is not otherwise selected.

## 14. Related chapters
[04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md](../04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md) · [06_FRONTEND/07_FORMS_AND_VALIDATION.md](../06_FRONTEND/07_FORMS_AND_VALIDATION.md) · [02_SYSTEM_ARCHITECTURE/06_REQUEST_RESPONSE_LIFECYCLE.md §2](../02_SYSTEM_ARCHITECTURE/06_REQUEST_RESPONSE_LIFECYCLE.md)
