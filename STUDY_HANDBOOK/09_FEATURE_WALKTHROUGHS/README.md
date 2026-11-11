# 09 — Feature Walkthroughs

> **Module:** 09 · Each chapter follows one verified feature from the user's tap to the database row and back.

Every walkthrough uses the same 14 sections, so you can jump straight to what you need:

| § | Section | Use it when… |
|---|---|---|
| 1 | Feature overview | you need the one-paragraph summary |
| 2 | User perspective | you need to know what the user sees |
| 3 | Why the feature exists | you are defending the feature |
| 4 | Business logic | you need the rules |
| 5 | Frontend implementation | you are changing the UI |
| 6 | Backend implementation | you are changing the API |
| 7 | Complete connection diagram | you need the whole path at a glance |
| 8 | Detailed code walkthrough | you need to understand specific functions |
| 9 | Data transformation | data looks wrong somewhere |
| 10 | Error handling | something failed |
| 11 | Important design decisions | you are about to redesign it |
| 12 | Interview questions | you are preparing to explain it |
| 13 | Practical exercise | you want to practise |
| 14 | Related chapters | you want depth on a concept |

Foundational ideas are linked, not repeated.

## The features

| # | Feature | Main screens | Main endpoints |
|---|---|---|---|
| 01 | [Authentication session](01_AUTHENTICATION_SESSION.md) | `/`, `/login`, `/signup`, Profile → Logout | `/signup/`, `/login/`, `/refresh/`, `/logout/`, `/protected/` |
| 02 | [Contact management](02_CONTACT_MANAGEMENT.md) | `/contacts` | `/contacts/`, `/contacts/:id/` |
| 03 | [Create a split transaction](03_CREATE_SPLIT_TRANSACTION.md) | `/transactions` → create modal | `POST /transactions/` |
| 04 | [View, search and sort transactions](04_VIEW_SEARCH_AND_SORT_TRANSACTIONS.md) | `/transactions`, `/transactions/:id` | `GET /transactions/`, `GET /transactions/:id/` |
| 05 | [Edit and delete a transaction](05_EDIT_AND_DELETE_TRANSACTION.md) | `/transactions/:id` → edit modal | `PATCH`, `DELETE /transactions/:id/` |
| 06 | [Settle a split](06_SETTLE_A_SPLIT.md) | transaction detail, contact page | `/transaction-splits/:id/settle/`, `/unsettle/` |
| 07 | [Individual lend/borrow](07_INDIVIDUAL_LEND_BORROW.md) | contact page | `/contacts/:id/individual-transactions/`, `/individual-transactions/:id/…` |
| 08 | [Contact balance and ledger](08_CONTACT_BALANCE_AND_LEDGER.md) | `/contacts/:id` | `GET /contacts/:id/balance/` |
| 09 | [Settle net balance](09_SETTLE_NET_BALANCE.md) | contact page | `POST /contacts/:id/settle-all/` |
| 10 | [Profile balance and pending settlements](10_PROFILE_BALANCE_AND_PENDING_SETTLEMENTS.md) | `/profile` | `GET /profile/balance/`, `/protected/` |
| 11 | [Share a statement](11_SHARE_STATEMENT.md) | contact page → share sheet | `GET /contacts/:id/statement/` |

Not covered because they do not exist: groups shared between users, recurring expenses, currencies other than ₹, receipts/attachments, push notifications, offline entry, a dashboard with charts (the `/dashboard` route is a legacy placeholder).

## How the features depend on each other

```mermaid
flowchart LR
    A[01 Auth] --> B[02 Contacts]
    B --> C[03 Create transaction]
    C --> D[04 View transactions]
    D --> E[05 Edit / delete]
    D --> F[06 Settle split]
    B --> G[07 Lend / borrow]
    F --> H[08 Contact balance]
    G --> H
    H --> I[09 Settle net balance]
    H --> J[10 Profile balance]
    H --> K[11 Share statement]
```
