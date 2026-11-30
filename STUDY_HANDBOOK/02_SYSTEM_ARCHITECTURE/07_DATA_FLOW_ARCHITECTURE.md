# 07 — Data Flow Architecture

> **Module:** 02 System Architecture · **Source files:** serializers, views, pages, `lib/datetime.ts`, `lib/statement.ts`

Data changes shape several times between a keypad press and a database row, and again on the way back. This chapter tracks those transformations and shows how a write ripples through the cache.

---

## 1. One amount's journey: "₹450 split three ways"

| Stage | Representation | Where |
|---|---|---|
| Keypad | The string `"450"` (could be `"300+150"` — an expression) | `CreateTransactionModal` state `amount` |
| Evaluated | The JavaScript number `450` | `evaluateExpression(amount)` |
| Split equally | Strings `"150.00"`, `"150.00"`, `"150.00"` (computed in whole paise to avoid float error) | `splitIntoEqualAmounts(450, 3)` |
| Request body | `total_amount: "450.00"`, `splits: [{amount: "150.00"}, …]` — strings with two decimals | payload in `handleCreateTransaction` |
| JSON over HTTP | `"450.00"` | Axios |
| DRF field | `Decimal("450.00")` (exact decimal, not a float) | `DecimalField` on the serializer |
| Database | `NUMERIC(10, 2)` (PostgreSQL) / decimal text (SQLite) | `total_amount` column |
| Back out of the serializer (model fields) | `Decimal` → **string** `"450.00"` in JSON | `DecimalField.to_representation` with DRF's default `COERCE_DECIMAL_TO_STRING = True` |
| Computed values | `remaining_amount` from a `SerializerMethodField`, and every amount in the hand-built dicts of `balance_view`, `statement_view`, `profile_balance_view` → JSON **number** `300.0` | DRF's JSON encoder turns a raw `Decimal` into a `float` |
| Frontend | Converted with `Number(...)` before arithmetic (works for both strings and numbers) | e.g. `Number(transaction.total_amount)`; contact page maps every amount with `Number()` inside `queryFn` |
| Display | `toLocaleString("en-IN", {minimumFractionDigits: 2})` → `"450.00"` (Indian digit grouping for large amounts) | pages |

> **Why it matters:** money must not pass through binary floating point when it is *stored*. SpendLog sends strings and lets the backend parse them into `Decimal`. The frontend does use JS numbers for *display and client-side checks*, and protects equal splits by working in integer paise (`Math.round(total * 100)`).

> **Watch out — one response, two number formats.** Verified (run) by rendering a real `GET /transactions/1/` during the audit:
>
> ```json
> {"total_amount": "30.00", "remaining_amount": 10.0,
>  "splits": [{"amount": "15.00", "settled_amount": "5.00", "remaining_amount": 10.0, "settled": false}]}
> ```
>
> Fields backed by a model `DecimalField` arrive as **strings**; values computed in Python (method fields, view dictionaries) arrive as **floats**. `/profile/balance/` can even return `"borrow": 0` (an integer) when nothing is borrowed, because the Python `sum()` of an empty list is `0`. The frontend survives this because it wraps every amount in `Number(...)`. If you ever compare amounts as strings, or need exact decimals in JavaScript, this inconsistency will bite. Making the computed fields `serializers.DecimalField(read_only=True)` (or returning `str(...)`) would make the API uniform.

## 2. One date's journey

| Stage | Value (user in India, UTC+5:30) | Where |
|---|---|---|
| Date and time inputs | `"2026-11-01"` and `"19:30"` | modal state |
| Combined | `"2026-11-01T19:30"` (no zone) | `` `${date}T${time}` `` |
| `toApiDateTime` | `"2026-11-01T14:00:00.000Z"` (UTC) | [lib/datetime.ts](../../frontend/lib/datetime.ts) |
| Django | aware `datetime(2026,11,1,14,0, tzinfo=UTC)` (`USE_TZ=True`) | `DateTimeField` |
| JSON out | `"2026-11-01T14:00:00Z"` | DRF |
| Display | `new Date(...).toLocaleString("en-IN")` → local 7:30 pm | pages |

Statement date filters go the same way: `statementBounds(from, to)` in [lib/statement.ts:160-168](../../frontend/lib/statement.ts#L160-L168) turns the local date `to` into "start of the *next* local day" in UTC, and the backend treats `from` as inclusive and `to` as exclusive.

## 3. From rows to a balance

```mermaid
flowchart LR
    S1["TransactionSplit rows<br/>(you paid, contact owes)"] --> L
    S2["TransactionSplit rows<br/>(contact paid, you owe)"] --> L
    I["IndividualTransaction rows<br/>(lend / borrow)"] --> L
    L["contact_ledger()<br/>uniform dicts:<br/>amount ±, settled_amount,<br/>remaining_amount, settled, date"] --> B["ledger_balance()<br/>Σ ± remaining"]
    L --> F["filter for tab / status / dates"]
    B --> R["JSON: balance + transactions"]
    F --> R
```

Sign convention, fixed in `contact_ledger` ([views.py:254-339](../../backend/accounts/views.py#L254-L339)): **positive = the contact owes you; negative = you owe the contact.** Expenses: `+split.amount` if you paid, `−split.amount` if the contact paid. Individual: `+amount` for lend, `−amount` for borrow.

## 4. How one write ripples through the cache

Writes in SpendLog never update the cache by hand except in one place (edit). They invalidate **key prefixes** and let TanStack Query refetch whatever is on screen.

```mermaid
flowchart TD
    subgraph Writes
        W1["create transaction"]
        W2["edit transaction"]
        W3["delete transaction"]
        W4["settle/unsettle split<br/>(detail page)"]
        W5["settle/unsettle, lend/borrow,<br/>delete individual, settle-all<br/>(contact page)"]
        W6["create/rename/delete contact"]
        W7["logout"]
    end
    subgraph Keys
        K1["['transactions']"]
        K2["['transaction', id]"]
        K3["['contactBalance', …]<br/>(includes statements)"]
        K4["['profileBalance']"]
        K5["['contacts']"]
        K6["entire cache"]
    end
    W1 --> K1 & K3 & K4
    W2 -- "setQueryData" --> K2
    W2 --> K1 & K3 & K4
    W3 --> K1 & K3 & K4
    W4 --> K2 & K1 & K3 & K4
    W5 --> K3 & K4 & K1
    W5 -- "prefix ['transaction']<br/>= every detail" --> K2
    W6 --> K5
    W7 -- "queryClient.clear()" --> K6
```

**What to notice:**
- Invalidating `["contactBalance"]` matches **every** key that starts with it: `["contactBalance", 3, false]`, `["contactBalance", 3, true]`, and the statement keys `["contactBalance", 3, "statement", …]`. That is why the statement query was deliberately nested under that prefix (comment in [ShareStatementSheet.tsx:62](../../frontend/components/contacts/ShareStatementSheet.tsx#L62)).
- The contact page invalidates `["transaction"]` — every cached transaction detail — because settling a split changes that transaction's detail view, and the page does not know which detail is cached.
- Renaming a contact invalidates only `["contacts"]`. Cached transactions and balances still show the **old** name until they go stale or are invalidated by something else. A small inconsistency worth knowing about.

## 5. Where business rules are enforced

| Rule | Frontend (UX) | Backend (authoritative) |
|---|---|---|
| Splits sum to total | `amountsMatch` disables/blocks submit | `validate()` → 400 |
| Exactly one payer | One `<select>` | `bool(payer_user) == bool(payer_contact)` → 400 |
| Payer appears in splits | Edit modal auto-adds; create modal does **not** (F8) | `payer_key not in participants` → 400 |
| Only own contacts | Only own contacts are listed | `owner_id != user.id` → 400 |
| Settle ≤ remaining | Sheet shows remaining; not enforced in input | `amount > remaining_amount` → 400 |
| Total/payer locked after settlement | Inputs disabled (`hasRealSettlement`) | `update()` → 400 |
| Settled participant amount locked | `readOnly` input | `update()` → 400 (since `646b8bd`; F1) |
| Contact delete blocked when used | Error dialog shows backend message | 400 if in splits or individual entries (since `646b8bd`; F3) |
| Total > 0, no negative shares | Keypad and toasts | `validate()` → 400 (since `646b8bd`; F20) |
| Individual delete only if unsettled | Delete button only when `settled_amount === 0` | 400 |

## Related chapters
- [06_FRONTEND/06_TANSTACK_QUERY_AND_CACHE.md](../06_FRONTEND/06_TANSTACK_QUERY_AND_CACHE.md)
- [04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md](../04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md)
- [09_FEATURE_WALKTHROUGHS/08_CONTACT_BALANCE_AND_LEDGER.md](../09_FEATURE_WALKTHROUGHS/08_CONTACT_BALANCE_AND_LEDGER.md)
