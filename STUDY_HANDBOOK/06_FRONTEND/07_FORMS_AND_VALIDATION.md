# 07 — Forms and Client-Side Validation

> **Module:** 06 Frontend · **Source files:** login/signup pages, [contacts/page.tsx](../../frontend/app/%28main%29/contacts/page.tsx), [contacts/[id]/page.tsx](../../frontend/app/%28main%29/contacts/[id]/page.tsx), [CreateTransactionModal.tsx](../../frontend/components/transactions/CreateTransactionModal.tsx), [EditTransactionModel.tsx](../../frontend/components/transactions/EditTransactionModel.tsx), [AmountKeypad.tsx](../../frontend/components/ui/AmountKeypad.tsx), [lib/datetime.ts](../../frontend/lib/datetime.ts)

No form library is used; every form is built from controlled inputs and `useState`.

---

## 1. Inventory of forms

| Form | Fields | Client checks | Server checks | On error |
|---|---|---|---|---|
| Login | username, password | — (only trims username) | `authenticate()` | toast (but see F19) |
| Signup | username, password, confirm | `required` attributes | serializer (unique, chars, match) | messages under fields |
| Create contact (sheet) | name | non-empty after trim | DB unique (500 on duplicate, F2) | console only |
| Rename contact (inline) | name | non-empty after trim | DB unique | console only |
| Settle (sheet) | amount (`type="number"`, `min=0`, `step=0.01`) | none | > 0, ≤ remaining | console only |
| Add lend/borrow (sheet) | direction, amount, note, date-time | amount > 0, date-time chosen | amount > 0, valid direction, own contact | message in sheet |
| Create transaction (modal) | payer, total (keypad expression), note, date, time, participants, split mode, per-person amounts/percentages | see §3 | `TransactionSerializer.validate` | toast for client errors; console for server errors |
| Edit transaction (modal) | same + settlement locks | see §4 | `validate` + `update()` locks | message in modal (`apiError`) |
| Share statement | status, from, to | `from <= to` | ISO datetimes with timezone | Retry button |

## 2. Controlled inputs — the pattern

```tsx
const [name, setName] = useState("");
<Input value={name} onChange={(e) => setName(e.target.value)} />
```

React state is the single source of truth. Submitting reads `name` from state, never from the DOM. Every SpendLog form follows this.

## 3. The create-transaction form

### 3.1 Amount entry with a calculator keypad

`AmountKeypad` lets users type expressions such as `450+120` or `1200/3`. The string is stored as-is; the number is computed whenever needed:

```ts
const transactionTotal = evaluateExpression(amount) ?? 0;
```

Two evaluators exist (a known duplication):

| Function | Location | Parentheses | Division by zero | Used by |
|---|---|---|---|---|
| `evaluateExpression` | `CreateTransactionModal.tsx:187` (the legacy `/transactions/new` page has no expressions — it uses plain `Number(...)`) | yes (recursive descent: expression → term → factor; unary `+`/`-`) | `null` (explicit check, plus a final `Number.isFinite` guard) | create modal |
| `calculateExpression` | exported from `AmountKeypad.tsx` | no (tokenize, then `*`/`/` pass, then `+`/`-` pass) | `null` | keypad display, edit modal, legacy edit page |

Both reject anything except digits, `.`, and operators — they never use JavaScript's `eval`, so typed text cannot run code.

### 3.2 Splitting money exactly: `splitIntoEqualAmounts`

```ts
// CreateTransactionModal.tsx:405-427 (reformatted)
function splitIntoEqualAmounts(total: number, count: number): string[] {
    if (count <= 0 || total <= 0) return [];
    const totalCents = Math.round(total * 100);
    const baseCents = Math.floor(totalCents / count);
    const remainderCents = totalCents - baseCents * count;
    return Array.from({ length: count }, (_, index) =>
        ((baseCents + (index < remainderCents ? 1 : 0)) / 100).toFixed(2)
    );
}
```

Worked example — ₹100 between 3 people:

| Step | Value |
|---|---|
| `totalCents` | 10000 |
| `baseCents` | 3333 |
| `remainderCents` | 1 |
| Result | `["33.34", "33.33", "33.33"]` — sums to exactly 100.00 |

Dividing `100 / 3` in floating point and rounding each share would give `33.33 × 3 = 99.99`, which the backend would reject. Working in integer paise avoids it.

### 3.3 Split modes

| Mode | Behaviour |
|---|---|
| **Equal** | Recomputed automatically whenever the total or the number of participants changes (an effect keeps it in sync) |
| **Amount** | Editing one person's amount marks them "manual"; the remainder is spread over the *non-manual* people (or, if everyone is manual, onto the last other person), again in whole paise |
| **Percentage** | Same idea in basis points (1/100 of a percent); amounts are derived from percentages; submit requires the percentages to total 100 (±0.005) |

### 3.4 Checks before submitting

```ts
// CreateTransactionModal.tsx — handleCreateTransaction (condensed)
if (!date || !time)               { toast.error("Please select date and time."); return; }
if (!transactionTotal)            { toast.error("Please enter a total amount."); return; }
if (!participants.length)         { toast.error("Please select at least one splittie."); return; }
if (hasInvalidParticipantAmount)  { toast.error("One or more split amounts contain an invalid expression."); return; }
if (!amountsMatch)                { toast.error("Split amounts must equal the total amount."); return; }
```

`amountsMatch` = total > 0, every amount valid and ≥ 0, `|total − assigned| < 0.005`, and (in percentage mode) percentages total 100.

**What the client does not check (F8):** that a *contact payer* is among the participants. The server rejects it, and the modal only logs the error:

```ts
} catch (error) {
    if (axios.isAxiosError(error)) {
        console.error("Transaction error:", error.response?.data);
    }
    ...
}
```

### 3.5 The payload

```ts
const payload = {
    payer_user: payerType === "user" ? user.id : null,
    payer_contact: payerType === "contact" ? payerContactId : null,
    total_amount: transactionTotal.toFixed(2),                       // "450.00"
    note,
    transaction_datetime: toApiDateTime(`${date}T${time}`),          // ISO UTC
    splits: participants.map((participant) => ({
        user: participant.type === "user" ? participant.id : null,
        contact: participant.type === "contact" ? participant.id : null,
        amount: (evaluateExpression(participant.amount) ?? 0).toFixed(2),
    })),
};
```

Each amount is sent as a two-decimal **string**, which DRF parses into an exact `Decimal`.

## 4. The edit-transaction form: locks mirror the backend

| Backend rule (`update()`) | Edit modal behaviour |
|---|---|
| Total locked after real settlement | Total input `disabled={hasRealSettlement}`, with the note "Total is locked because a split has been settled." |
| Payer locked after real settlement | Payer picker disabled (`changePayer` returns early) |
| Settled participants cannot be removed | No remove button when `isLocked(split)` |
| Settled participants' amounts are fixed (400 since `646b8bd`) | Amount input `readOnly` and excluded from redistribution (`distributeEqually`, `amountsFromPercentages` keep locked cents) |
| New payer must be in splits | `changePayer` **adds** the new payer automatically |
| Percentages | Always converted to amounts before saving |

`hasRealSettlement` and `isLockedSplit` use the same definition as the backend: settlement on anyone *other than the original payer*. Keeping the two in sync is manual — if you change one, change the other.

Errors from the server are flattened by `apiError(data)` into text such as `total_amount: The transaction total cannot be changed after settlement activity.` and shown in the modal.

## 5. Dates and times

| Input | Produces | Converted by |
|---|---|---|
| `<input type="date">` + `<input type="time">` (modals) | `"2026-11-01"`, `"19:30"` | `toApiDateTime("2026-11-01T19:30")` |
| `<input type="datetime-local">` (lend/borrow sheet) | `"2026-11-01T19:30"` | `toApiDateTime(...)` |
| Statement `from`/`to` date inputs | `"2026-10-01"` | `statementBounds()` → start of day / start of next day, as ISO |

```ts
// lib/datetime.ts
export function toApiDateTime(local: string) {
    const date = new Date(local);
    return Number.isNaN(date.getTime()) ? local : date.toISOString();
}
```

`new Date("YYYY-MM-DDTHH:mm")` (no `Z`) is parsed as **local** time; `toISOString()` converts to UTC with a `Z`. If parsing fails, the original string is sent and the backend's validation decides.

## 6. Validation layering — summary

```mermaid
flowchart LR
    A["Input attributes<br/>type, min, step, required"] --> B["Handler checks<br/>toasts / inline messages"] --> C["Serializer field validation"] --> D["Serializer validate()"] --> E["update() locks"] --> F["Database constraints"]
```

The left side is for **speed and clarity**; the right side is for **correctness and security**. Everything on the left can be bypassed with curl; nothing on the right can.

## Related chapters
- [09_FEATURE_WALKTHROUGHS/03_CREATE_SPLIT_TRANSACTION.md](../09_FEATURE_WALKTHROUGHS/03_CREATE_SPLIT_TRANSACTION.md)
- [04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md](../04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md)
