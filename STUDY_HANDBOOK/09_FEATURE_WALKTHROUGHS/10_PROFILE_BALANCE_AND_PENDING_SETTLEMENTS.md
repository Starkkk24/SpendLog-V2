# Feature 10 — Profile Balance and Pending Settlements

> **Source files:** [profile/page.tsx](../../frontend/app/%28main%29/profile/page.tsx), [ContactBalanceList.tsx](../../frontend/components/profile/ContactBalanceList.tsx), [services/balance.ts:22-28](../../frontend/services/balance.ts#L22-L28), [views.py:491-571](../../backend/accounts/views.py#L491-L571), tests `ProfileBalanceTests` ([tests.py:677](../../backend/accounts/tests.py#L677)) · **Latest change:** `8e648b9` (2026-11-02)

## 1. Feature overview
The Profile tab summarises your whole financial position: overall balance, total lent (others owe you), total borrowed (you owe others), and a list of every contact with an open balance, filterable by direction. It also hosts Logout.

## 2. User perspective
- Card with your username and **Overall Balance** "+₹700.00 — People owe you" (green), red when negative, "All accounts are balanced" at zero.
- **Financial Summary**: Lent ₹X / Borrowed ₹Y cards. Tapping one filters the list below and scrolls to it.
- **Pending Settlements**: segmented All (n) / Lent (n) / Borrowed (n); rows with avatar, name, "2 pending items", amount and "owes you" / "you owe"; tap → contact page.
- **Account → Logout**.

## 3. Why the feature exists
To answer "overall, am I up or down, and with whom?" without visiting every contact.

## 4. Business logic
For every open item (remaining > 0), add its remaining amount to the right contact:

| Item | Contact credited | Sign |
|---|---|---|
| You paid; contact's split | split's contact | `+` |
| Your contact paid; your split | the paying contact | `−` |
| Lend | entry's contact | `+` |
| Borrow | entry's contact | `−` |

Then per contact: `balance` = net sum, `open_count` = number of open items. Contacts whose items **net to exactly 0** are dropped (they are "settled up" in effect). The list is sorted by absolute balance, largest first.

`lend` = Σ positive contact balances, `borrow` = Σ |negative contact balances|, `profile_balance` = `lend − borrow`. Because these use **net** per-contact values, they add up to the list exactly (comment: "Lent/borrow are net per contact, so they add up to the lists").

Worked example from `test_contacts_are_net_and_sorted_by_size`:

| Contact | Items | Net | open_count |
|---|---|---|---|
| alice | lent 1000; alice paid 300 for you | +700 | 2 |
| bob | borrowed 900, 100 repaid | −800 | 1 |
| **Result** | sorted: bob (800), alice (700) | lend 700, borrow 800, profile −100 | |

## 5. Frontend implementation
| Piece | Detail |
|---|---|
| Queries | `["currentUser"]` → `getCurrentUser()` (username from `user`), `["profileBalance"]` → `getProfileBalance()` |
| State | `balanceFilter` ("all" / "lent" / "borrowed"), `pendingRef` (scroll target) |
| Conversion | `Number(...)` for every amount, including each contact's `balance` |
| `ContactBalanceList` | Pure component: splits contacts into `lent` (balance > 0) and `borrowed` (< 0), shows counts in the segmented control, empty states per filter |
| Error state | Shows **Logout** so a user is never trapped (`cd0a08b`) |

## 6. Backend implementation
| Query | SQL shape |
|---|---|
| Splits | `TransactionSplit` where `(contact IS NOT NULL ∧ transaction.payer_user = me) ∨ (transaction.payer_contact.owner = me ∧ user = me)`, `select_related("contact", "transaction", "transaction__payer_contact")` |
| Individual | `IndividualTransaction` where `contact.owner = me`, `select_related("contact")` |
| Total | **2 queries** (Verified (run)); test asserts ≤ 3 |

## 7. Complete connection diagram
```mermaid
flowchart LR
    P["/profile"] --> Q1["useQuery currentUser"] --> E1["GET /protected/"]
    P --> Q2["useQuery profileBalance"] --> E2["GET /profile/balance/"]
    E2 --> V["profile_balance_view"]
    V --> S["splits (1 JOIN query)"]
    V --> I["individual entries (1 JOIN query)"]
    S --> A["add(contact, ±remaining)"]
    I --> A
    A --> N["drop net-zero contacts · sort by |balance|"]
    N --> R["{profile_balance, lend, borrow, contacts[]}"]
    R --> C["Balance card · summary cards · ContactBalanceList"]
```

## 8. Detailed code walkthrough
```python
# views.py:497-507 — a nested helper that closes over `contacts`
contacts = {}

def add(contact, amount):
    entry = contacts.setdefault(contact.id, {
        "id": contact.id, "name": contact.name, "balance": 0, "open_count": 0,
    })
    entry["balance"] += amount
    entry["open_count"] += 1
```

`setdefault` creates the entry the first time a contact is seen. The `contact` objects come from `select_related`, so `contact.name` costs no query.

```python
# views.py:556-564
balances = sorted(
    (entry for entry in contacts.values() if entry["balance"] != 0),
    key=lambda entry: -abs(entry["balance"]),
)
lend = sum(entry["balance"] for entry in balances if entry["balance"] > 0)
borrow = -sum(entry["balance"] for entry in balances if entry["balance"] < 0)
```

> **Note:** a contact whose items net to zero but still has open items (e.g. lent 40, borrowed 40, both unsettled) is hidden from the list (`test_settled_and_cancelled_out_contacts_are_excluded`) — yet its items still appear as unsettled on the contact's own page.

## 9. Data transformation
`Decimal` sums → JSON numbers (`700.0`), or the integer `0` for an empty `sum()` → `Number()` → `toFixed(2)` → "₹700.00". The sign decides colour and "owes you" / "you owe".

## 10. Error handling
Either query failing shows "Failed to load profile." with a **Logout** button. No partial display.

## 11. Important design decisions
| Decision | Note |
|---|---|
| Net per contact for lent/borrowed | *Known (comment):* totals match the list. Alternative (gross sums) would double count people you both owe and are owed by |
| Hide net-zero contacts | *Known (comment):* "Contacts whose items cancel out are settled up" |
| Same backend helper style as balances, but not `contact_ledger` | Computing a ledger per contact would be N queries; this view reads everything in 2 |
| Logout in the error state | *Known (commit `cd0a08b`)* |

## 12. Interview questions
- **Beginner:** What is the difference between "Lent" and "Borrowed" on the Profile page?
- **Intermediate:** Why can't this view simply call `contact_ledger()` for each contact? What would that do to the query count?
- **Advanced:** Should a contact with +40 and −40 open items be shown? Argue both sides from a user's and an accountant's view.

## 13. Practical exercise
Change the view to also return `gross_lend` and `gross_borrow` (sums before netting) and display them in small text under the summary cards. Update `test_contacts_are_net_and_sorted_by_size` accordingly.

## 14. Related chapters
[08_CONTACT_BALANCE_AND_LEDGER.md](08_CONTACT_BALANCE_AND_LEDGER.md) · [06_FRONTEND/03_COMPONENTS_STATE_PROPS_AND_HOOKS.md §2](../06_FRONTEND/03_COMPONENTS_STATE_PROPS_AND_HOOKS.md) · [01_AUTHENTICATION_SESSION.md](01_AUTHENTICATION_SESSION.md)
