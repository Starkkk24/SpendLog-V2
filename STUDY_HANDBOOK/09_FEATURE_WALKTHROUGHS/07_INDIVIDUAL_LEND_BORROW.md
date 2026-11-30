# Feature 07 — Individual Lend / Borrow

> **Source files:** [contacts/[id]/page.tsx](../../frontend/app/%28main%29/contacts/[id]/page.tsx) (form at lines 266-307), [services/transactions.ts:93-148](../../frontend/services/transactions.ts#L93-L148), [views.py:734-975](../../backend/accounts/views.py#L734-L975), [serializers.py:512-570](../../backend/accounts/serializers.py#L512-L570), [models.py:111-142](../../backend/accounts/models.py#L111-L142)

## 1. Feature overview
Record a direct loan with one contact — "You lent ₹500" or "You borrowed ₹200" — without creating a split expense. Entries can be settled partly or fully, unsettled, and deleted while untouched.

## 2. User perspective
- On a contact's page: **Add Transaction** → sheet with **Lend / Borrow** toggle, amount, note, date-time → Save.
- The entry appears in the ledger as "You lent" / "You borrowed" with a **Personal** badge.
- A trash icon appears only while nothing has been settled; Settle / Unsettle work like splits.

## 3. Why the feature exists
Not every money movement is a shared bill. Lending cash to a friend fits poorly into "payer + splits"; a separate model keeps both concepts simple (`3a44bd2`).

## 4. Business logic
| Rule | Where |
|---|---|
| Contact must be yours | View lookup `owner=user` → 404; serializer `validate()` again |
| Direction ∈ {lend, borrow} | Model `choices` → DRF `ChoiceField` |
| Amount > 0 | Client check + serializer `validate()` |
| Date-time required | Client check + `DateTimeField` |
| Balance sign: lend `+`, borrow `−` | `contact_ledger`, `profile_balance_view` |
| Delete only if `settled_amount == 0` | Backend 400 + UI hides the button (`ccef783`) |
| Settle/unsettle rules as for splits | `settle_individual_transaction_view` |

## 5. Frontend implementation
| State | `showIndividualForm`, `individualDirection`, `individualAmount`, `individualNote`, `individualDateTime`, `savingIndividual`, `individualError` |
|---|---|
| Create | `handleCreateIndividualTransaction()` — validates, `createIndividualTransaction(contactId, {direction, amount, note, transaction_datetime: toApiDateTime(...)})`, resets the form, invalidates |
| Delete | `setDeleteIndividualId(id)` → confirm dialog → `deleteIndividualTransaction(id)` |
| Settle/unsettle | Shared handlers that branch on `row.type === "individual"` |
| Display | Rows come from the **balance** endpoint (`type: "individual"`), not from `GET /contacts/:id/individual-transactions/` |

## 6. Backend implementation
| URL | Method | View | Lookup |
|---|---|---|---|
| `/contacts/:contact_id/individual-transactions/` | GET, POST | `individual_transaction_list` | `Contact.objects.get(id=…, owner=user)` → 404 `{"error": "Contact not found."}` |
| `/individual-transactions/:id/settle/` | POST | `settle_individual_transaction_view` | `.get(id=…, contact__owner=user)` |
| `/individual-transactions/:id/unsettle/` | POST | `unsettle_individual_transaction_view` | same |
| `/individual-transactions/:id/` | DELETE | `delete_individual_transaction_view` | same; 400 if any settlement |

## 7. Complete connection diagram
```mermaid
flowchart LR
    F["Add Transaction sheet<br/>Lend · ₹500 · note · date"] --> H["handleCreateIndividualTransaction()"]
    H --> S["createIndividualTransaction(4, {...})"]
    S --> E["POST /contacts/4/individual-transactions/"]
    E --> V["individual_transaction_list<br/>contact = get(id=4, owner=me)"]
    V --> Z["IndividualTransactionSerializer<br/>context: request, contact<br/>validate(): owner, amount > 0"]
    Z --> DB[("accounts_individualtransaction<br/>contact_id=4, direction=lend")]
    V --> R["201 {id, contact_name, remaining_amount, …}"]
    R --> I["invalidate contactBalance(4), profileBalance, …"]
    I --> B["GET /contacts/4/balance/ → row type 'individual', amount +500"]
```

## 8. Detailed code walkthrough
**Why the contact travels through `context`** ([views.py:771-794](../../backend/accounts/views.py#L771-L794)):

```python
serializer = IndividualTransactionSerializer(
    data=request.data,
    context={"request": request, "contact": contact},
)
if serializer.is_valid():
    individual_transaction = serializer.save(contact=contact)
```

`contact` is read-only in the serializer, so a client cannot redirect the entry to another contact by putting `contact` in the body. The URL decides; the view verifies ownership; `save(contact=…)` injects it into `validated_data` for `create()`. The serializer re-checks ownership using `contact.owner_id` (no extra query — `test_own_contact_validates_without_queries` asserts **zero** queries during validation).

**Delete protection** ([views.py:828-837](../../backend/accounts/views.py#L828-L837)): once any amount has been settled, the entry is part of the money history and cannot be removed — unlike transactions (F6).

## 9. Data transformation
`"500"` (input) → `{"direction": "lend", "amount": "500", "note": "", "transaction_datetime": "2026-11-01T14:00:00.000Z"}` → row (`settled_amount` 0) → ledger row `{"type": "individual", "direction": "lend", "amount": 500.0, "paid_by": "<your username>", "remaining_amount": 500.0, …}` → UI "You lent · +₹500.00".

## 10. Error handling
| Case | Response | UI |
|---|---|---|
| Amount ≤ 0 | 400 `{"amount": ["Amount must be greater than zero."]}` | Client blocks first ("Enter a valid amount.") |
| No date | — | Client: "Select a date and time." |
| Foreign or unknown contact | 404 `{"error": "Contact not found."}` | "Contact not found." in the sheet |
| Invalid direction (API only) | 400 `{"direction": ["\"gift\" is not a valid choice."]}` | Generic "Failed to create transaction." (the UI only reads `.error`) |
| Delete after settlement | 400 | Button not offered |
| Server-side validation failure | also printed to Render logs (`print(...)`, F14) | — |

## 11. Important design decisions
| Decision | Note |
|---|---|
| Separate model from `Transaction` | *Inferred from `3a44bd2`:* simpler than forcing loans into payer + splits |
| Contact from the URL, not the body | *Verified (code):* read-only field + `save(contact=…)` |
| No list endpoint used by the UI | The balance endpoint already merges all rows |
| Delete blocked after settlement | *Known (`ccef783` "protect and delete settled individual transactions")* |

## 12. Interview questions
- **Beginner:** What does `direction` control in the balance calculation?
- **Intermediate:** Why is `contact` read-only in `IndividualTransactionSerializer`, and how does the contact get saved?
- **Advanced:** Could individual transactions be modelled as a `Transaction` with two splits instead? Compare the data model, queries and UI.

## 13. Practical exercise
Add editing of individual entries (`PATCH /individual-transactions/:id/`) with the rule "amount can change only if nothing is settled". Write the view, a service function, and a test.

## 14. Related chapters
[08_CONTACT_BALANCE_AND_LEDGER.md](08_CONTACT_BALANCE_AND_LEDGER.md) · [04_BACKEND/06_SERIALIZERS.md §8](../04_BACKEND/06_SERIALIZERS.md) · [06_SETTLE_A_SPLIT.md](06_SETTLE_A_SPLIT.md)
