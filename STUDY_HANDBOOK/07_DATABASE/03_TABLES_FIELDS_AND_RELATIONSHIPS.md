# 03 — Tables, Fields and Relationships

> **Module:** 07 Database · **Source:** [models.py](../../backend/accounts/models.py)

Each relationship in SpendLog, what it means in the real world, and how the code navigates it.

---

## 1. User → Contact (one-to-many)

| | |
|---|---|
| Real-world meaning | "These are the people *I* track money with." |
| Column | `accounts_contact.owner_id` |
| Forward (Python) | `contact.owner` / `contact.owner_id` |
| Reverse | `user.contacts.all()` |
| Typical query | `Contact.objects.filter(owner=request.user)` |
| Rule | Names unique per owner |

Two users may each have a contact called "alice"; they are unrelated rows.

## 2. Transaction → payer (each transaction has one payer, stored in one of two columns)

| | `payer_user` | `payer_contact` |
|---|---|---|
| Meaning | **You** paid | **One of your contacts** paid |
| Column | `payer_user_id` | `payer_contact_id` |
| Reverse | `user.transactions_paid_as_user` | `contact.transactions_paid_as_contact` |
| Ownership query | `Q(payer_user=user)` | `Q(payer_contact__owner=user)` |

This "two nullable columns, exactly one set" design is sometimes called an **exclusive arc**. Alternatives and trade-offs are in [04_KEYS_CONSTRAINTS_AND_ON_DELETE.md §4](04_KEYS_CONSTRAINTS_AND_ON_DELETE.md).

## 3. Transaction → TransactionSplit (one-to-many, the core relationship)

| | |
|---|---|
| Meaning | "Who shares this bill, and how much each owes / has repaid" |
| Column | `accounts_transactionsplit.transaction_id` |
| Reverse | `transaction.splits.all()` |
| Delete rule | `CASCADE` |
| Invariant (enforced in `validate()`) | Σ `split.amount` = `transaction.total_amount`; the payer appears exactly once; each participant at most once |

## 4. TransactionSplit → participant (user or contact)

| Participant | Column | Meaning |
|---|---|---|
| You | `user_id` | Your own share |
| A contact | `contact_id` | Their share |

How the participant and the payer combine decides who owes whom — this is the heart of every balance calculation:

| Payer | Split participant | Meaning | Counted in your balance with that contact? |
|---|---|---|---|
| You | You | Your own share; auto-settled | No |
| You | Contact C | **C owes you** `amount − settled_amount` | Yes, **+** |
| Contact C | You | **You owe C** | Yes, **−** |
| Contact C | C | C's own share; auto-settled | No |
| Contact C | Contact D | D owes C — a debt between two of *your contacts* | **No** — SpendLog only tracks debts involving you |

The last row is easy to miss: if alice paid and bob participated, the app records it (bob's split exists) but it never appears in any balance, because neither side is you. `contact_splits()` and `profile_balance_view` both filter to the "you are one side" cases.

## 5. Contact → IndividualTransaction (one-to-many)

| | |
|---|---|
| Meaning | Direct loans: "I lent alice ₹500", "I borrowed ₹200 from bob" |
| Column | `accounts_individualtransaction.contact_id` |
| Reverse | `contact.individual_transactions.all()` |
| Sign in balances | `lend` → **+** (they owe you), `borrow` → **−** (you owe them) |
| Ownership query | `filter(contact__owner=user)` |

## 6. Field-by-field semantics

| Field | Meaning | Who sets it |
|---|---|---|
| `Contact.name` | Display name | User (create/rename) |
| `*.created_at` | When the row was inserted | Django (`auto_now_add`) |
| `Transaction.transaction_datetime` / `IndividualTransaction.transaction_datetime` | When the money event happened (can be in the past) | User |
| `Transaction.total_amount` | Bill total | User |
| `Transaction.note`, `IndividualTransaction.note` | Free text | User |
| `TransactionSplit.amount` | That participant's share | User (via split modes) |
| `TransactionSplit.settled_amount` | Repaid so far | Server: auto at create for the payer; settle/unsettle endpoints; settle-all |
| `IndividualTransaction.direction` | `lend` or `borrow` | User |
| `IndividualTransaction.amount` | Loan amount | User |
| `IndividualTransaction.settled_amount` | Repaid so far | Settle endpoints |

Derived (never stored): `remaining_amount = amount − settled_amount`, `settled = (settled_amount == amount)`, every balance.

## 7. Navigation cheat-sheet

| Starting from | To get | Write |
|---|---|---|
| a user | their contacts | `user.contacts.all()` |
| a contact | its owner | `contact.owner` |
| a transaction | its splits | `transaction.splits.all()` |
| a split | its transaction's payer contact | `split.transaction.payer_contact` |
| a user | every split involving them as a participant | `TransactionSplit.objects.filter(user=user)` |
| a user | every lend/borrow entry | `IndividualTransaction.objects.filter(contact__owner=user)` |
| a contact | every split where they owe you | `TransactionSplit.objects.filter(transaction__payer_user=user, contact=contact)` |

## Related chapters
- [02_SPENDLOG_ER_DIAGRAM.md](02_SPENDLOG_ER_DIAGRAM.md)
- [09_FEATURE_WALKTHROUGHS/08_CONTACT_BALANCE_AND_LEDGER.md](../09_FEATURE_WALKTHROUGHS/08_CONTACT_BALANCE_AND_LEDGER.md)
