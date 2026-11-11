# Feature 11 — Share a Statement (WhatsApp Text, Copy, PNG Image)

> **Source files:** [ShareStatementSheet.tsx](../../frontend/components/contacts/ShareStatementSheet.tsx), [lib/statement.ts](../../frontend/lib/statement.ts), [lib/statementImage.ts](../../frontend/lib/statementImage.ts), [services/balance.ts:30-42](../../frontend/services/balance.ts#L30-L42), [views.py:434-487](../../backend/accounts/views.py#L434-L487) · **Introduced:** `7b2683b`, `dc6bb94`, `2919a9e` (2026-11-01 → 11-02)

## 1. Feature overview
Build a statement of what you and a contact owe each other — filtered by status and date range — and send it as a WhatsApp message (monospace table), copy it, or share it as a PNG image.

## 2. User perspective
1. On a contact's page, tap the share icon → **Share statement** sheet.
2. Choose **Unsettled / Settled / All** and optional **From / To** dates.
3. A live preview updates.
4. Buttons: **Share image** (system share sheet on phones, download on desktop), **Copy**, **WhatsApp** (opens `wa.me` with the text).

Example text — real output of `buildStatementMessage` (compiled from `lib/statement.ts` and run during the audit with three sample rows, time zone Asia/Kolkata):

````text
*Expenses with alice*
1 Oct – 7 Nov 2026 · Unsettled

```
Date   Item / Description  Paid/Lent by Me        Paid/Lent by You
------------------------------------------------------------------
2 Oct  Movie tickets       -                      ₹200 (Paid)
3 Oct  Dinner              ₹150 (Paid, ₹50 left)  -
5 Oct  Cash                ₹500 (Lent)            -
------------------------------------------------------------------
Net Result: You owe me ₹350
```
````

The outer `*…*` makes the title bold in WhatsApp; the inner triple backticks make the table monospace. "Me" is you (the sender), "You" is the contact.

## 3. Why the feature exists
Your contacts do not use SpendLog. A clear statement they can read in WhatsApp is how the numbers leave the app.

## 4. Business logic
| Rule | Where |
|---|---|
| `status`: `unsettled` (not fully settled — includes partial), `settled` (**fully** settled only), `all` | `statement_view` |
| Dates: `from` inclusive, `to` exclusive, both must be ISO datetimes **with a timezone** | `statement_view` (400 otherwise) |
| The UI's "To" date means *through the end of that day* | `statementBounds()` sends the start of the next local day |
| `from > to` | UI marks both inputs invalid and disables the query |
| Balance = `ledger_balance` of the **filtered** rows | `statement_view` (differs from the balance page, which nets all rows) |
| Text rows oldest first; "Me" = you, "You" = the contact (written from the sender's side) | `statementLines()` |
| Partial rows show "₹X left"; ✓ only marks settled rows in "All" | `statementLines()` |

Note the difference from the balance page's Settled tab, which includes **partially** settled rows; the statement's `settled` filter does not.

## 5. Frontend implementation
| Piece | Detail |
|---|---|
| Query | `["contactBalance", contactId, "statement", status, from, to]`, `enabled: open && !rangeInvalid`, `placeholderData: keepPreviousData` |
| Text | `buildStatementMessage(...)` — computed on every render from the data |
| Image | An effect calls `renderStatementImage(...)` whenever data changes and stores `{blob, url}`; the previous object URL is revoked when replaced |
| Share image | `navigator.canShare({files})` → `navigator.share` (ignores the user cancelling with `AbortError`); else a hidden `<a download>` |
| Copy | `navigator.clipboard.writeText` on HTTPS; textarea + `execCommand("copy")` fallback on plain-HTTP LAN testing |
| WhatsApp | `window.open("https://wa.me/?text=" + encodeURIComponent(message), "_blank", "noopener,noreferrer")` |

Why pre-render the image? Browsers only allow `navigator.share()` directly inside a user gesture; drawing a canvas on tap could take long enough to lose that permission (comment in the file).

## 6. Backend implementation
`statement_view` validates `status` and the bounds (see [04_BACKEND/09_REQUEST_RESPONSE_HANDLING.md §1](../04_BACKEND/09_REQUEST_RESPONSE_HANDLING.md)), then reuses `contact_ledger` and `ledger_balance`. Same 3 queries as the balance endpoint. Tests: `test_statement_unsettled_includes_partial_rows`, `test_statement_settled_only_fully_settled_rows`, `test_statement_all_defaults_to_every_row`, `test_statement_date_range_is_from_inclusive_to_exclusive`, `test_statement_rejects_bad_params`, `test_statement_hides_other_users_contacts`.

## 7. Complete connection diagram
```mermaid
flowchart TD
    U["Share sheet: status + from/to"] --> B["statementBounds(from, to)<br/>local dates → ISO (to = next day)"]
    B --> Q["useQuery([... 'statement', status, from, to])"]
    Q --> E["GET /contacts/4/statement/?status=…&from=…&to=…"]
    E --> V["statement_view → validate → contact_ledger → filter → ledger_balance"]
    V --> D["{balance, transactions}"]
    D --> T["buildStatementMessage()<br/>monospace table text"]
    D --> I["renderStatementImage()<br/>Canvas → PNG Blob"]
    T --> C["Copy (Clipboard API / fallback)"]
    T --> W["wa.me link"]
    I --> S["navigator.share({files}) or download"]
```

## 8. Detailed code walkthrough
**Column alignment** ([lib/statement.ts:128-157](../../frontend/lib/statement.ts#L128-L157)): amounts are padded to a common width so "(Paid)" labels line up; then each column is padded to its longest cell, joined with two spaces, and wrapped in triple backticks — WhatsApp renders that as monospace, so the table stays aligned.

**Money format** — `money()` prints `₹800` for whole numbers and `₹120.50` otherwise, with Indian digit grouping (`en-IN`).

**Image size limits** ([lib/statementImage.ts:52-59](../../frontend/lib/statementImage.ts#L52-L59)): the canvas is drawn at up to 2× for sharpness, but scaled down for long statements so it stays under browser canvas limits (iOS caps at about 16.7 million pixels):

```ts
const scale = Math.min(2, 16000 / height, Math.sqrt(16_000_000 / (WIDTH * height)));
```

**Font loading**: `Promise.allSettled` over `document.fonts.load(...)` — `allSettled`, not `all`, because one missing fallback face would otherwise reject everything (comment in the file).

## 9. Data transformation
UI dates `"2026-10-01"`/`"2026-11-07"` → `{from: "2026-09-30T18:30:00.000Z", to: "2026-11-07T18:30:00.000Z"}` (for UTC+5:30) → backend aware datetimes → filtered rows → JSON numbers → `Number()` → `StatementLine` objects → text table and canvas drawing → Blob → `File("SpendLog-alice.png")`.

## 10. Error handling
| Case | UI |
|---|---|
| `from > to` | Inputs marked invalid; no request |
| Request fails | Error + **Retry** |
| Image rendering fails | Image share disabled (`imageFailed`); text still works |
| Share cancelled | Ignored (`AbortError`) |
| Share/copy fails | Toast "Couldn't share the image" / "Couldn't copy the message" |
| Bad parameters (API only) | 400 with an `error` message |

## 11. Important design decisions
| Decision | Note |
|---|---|
| Build text and image in the browser | *Inferred:* no server rendering needed; uses the app's own fonts and colours |
| Query key under `contactBalance` | *Known (comment):* any balance change refreshes open statements |
| Timezone-aware bounds required by the API | *Known (Phase 6 timezone fix):* avoids UTC-vs-local off-by-one-day errors |
| `wa.me` deep link | Works without a WhatsApp API or account |

## 12. Interview questions
- **Beginner:** Why does the UI send the start of the *next* day as `to`?
- **Intermediate:** Why does the image get rendered before the user taps "Share image"?
- **Advanced:** The statement's `settled` filter differs from the balance page's Settled tab. Is that a bug or a feature? How would you make the semantics explicit in the API?

## 13. Practical exercise
Add the contact's name and the generation date to the PNG footer, and a unit test (with any JS test runner you choose to add) for `statementBounds` across a daylight-saving boundary.

## 14. Related chapters
[08_CONTACT_BALANCE_AND_LEDGER.md](08_CONTACT_BALANCE_AND_LEDGER.md) · [06_FRONTEND/09_FRONTEND_FUNCTION_REFERENCE.md §A](../06_FRONTEND/09_FRONTEND_FUNCTION_REFERENCE.md) · [02_SYSTEM_ARCHITECTURE/07_DATA_FLOW_ARCHITECTURE.md §2](../02_SYSTEM_ARCHITECTURE/07_DATA_FLOW_ARCHITECTURE.md)
