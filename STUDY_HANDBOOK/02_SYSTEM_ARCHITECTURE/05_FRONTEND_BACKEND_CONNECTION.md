# 05 — Frontend ↔ Backend Connection Map

> **Module:** 02 System Architecture · **Source files:** `frontend/services/*.ts`, `frontend/lib/api.ts`, `backend/backend/urls.py`, `backend/accounts/views.py`

This chapter answers one question precisely: **for every button that touches data, which function runs on each side?**

---

## 1. The contract between the two halves

The frontend and backend share no code. They agree on four things only:

| Agreement | Frontend side | Backend side |
|---|---|---|
| Where the API is | `baseURL: process.env.NEXT_PUBLIC_API_URL` in [lib/api.ts:4-6](../../frontend/lib/api.ts#L4-L6) | Whatever host Render serves; must be in `ALLOWED_HOSTS` |
| Who is calling | `Authorization: Bearer <access>` header ([lib/api.ts:11-21](../../frontend/lib/api.ts#L11-L21)) | `JWTAuthentication` ([settings.py:68-72](../../backend/backend/settings.py#L68-L72)) |
| Which browser origins may call | — (the browser enforces it) | `CORS_ALLOWED_ORIGINS` ([settings.py:86-91](../../backend/backend/settings.py#L86-L91)) |
| Request and response shapes | TypeScript types declared *locally in each page* (e.g. `type Transaction` in `transactions/page.tsx`) | Serializer fields and hand-built dicts |

> **Watch out:** the response types are duplicated per page and not generated from the backend. If you rename a field in a serializer, TypeScript will **not** warn you; the page will just read `undefined`. Example already in the code: modals declare `CurrentUser = { id, username }`, but `/protected/` returns `{ message, id, user }` (finding F13).

## 2. The connection map

```mermaid
flowchart LR
    subgraph Pages
        LP["login/page"]
        SP["signup/page"]
        CL["contacts/page"]
        CD["contacts/[id]/page"]
        SS["ShareStatementSheet"]
        TL["transactions/page"]
        CT["CreateTransactionModal"]
        TD["transactions/[id]/page"]
        ET["EditTransactionModal"]
        PR["profile/page"]
    end

    subgraph Services
        A1["auth.login / signup / logout"]
        A2["auth.getCurrentUser"]
        C1["contacts.getContacts / create / update / delete"]
        B1["balance.getBalance / settleContactBalance"]
        B2["balance.getStatement"]
        B3["balance.getProfileBalance"]
        T1["transactions.getTransactions / getTransaction"]
        T2["transactions.create / update / deleteTransaction"]
        T3["transactions.settleSplit* / unsettleSplit"]
        T4["transactions.*IndividualTransaction*"]
    end

    subgraph Endpoints
        E1["/login/ · /signup/ · /logout/"]
        E2["/protected/"]
        E3["/contacts/ · /contacts/:id/"]
        E4["/contacts/:id/balance/ · /settle-all/"]
        E5["/contacts/:id/statement/"]
        E6["/profile/balance/"]
        E7["/transactions/ · /transactions/:id/"]
        E8["/transaction-splits/:id/settle|unsettle/"]
        E9["/contacts/:id/individual-transactions/<br/>/individual-transactions/:id/…"]
    end

    LP --> A1
    SP --> A1
    PR --> A1
    PR --> A2
    PR --> B3
    CT --> A2
    ET --> A2
    CL --> C1
    CT --> C1
    ET --> C1
    CD --> B1
    CD --> T3
    CD --> T4
    SS --> B2
    TL --> T1
    CT --> T2
    TD --> T1
    TD --> T2
    TD --> T3
    ET --> T1
    ET --> T2

    A1 --> E1
    A2 --> E2
    C1 --> E3
    B1 --> E4
    B2 --> E5
    B3 --> E6
    T1 --> E7
    T2 --> E7
    T3 --> E8
    T4 --> E9
```

**What to notice:** the contact page (`CD`) and the transaction detail page (`TD`) both settle splits through the *same* service functions and the *same* endpoint. Settlement logic exists once on the backend, not per screen.

## 3. Full trace table

| UI action | Component → handler | Service function | HTTP | Django view | Serializer / helper | Response used for |
|---|---|---|---|---|---|---|
| Log in | `LoginPage.handleSubmit` | `login(username.trim(), password)` | POST `/login/` | `LoginAPI.post` | `authenticate`, `RefreshToken.for_user` | Tokens saved to `localStorage`; navigate to `/transactions` |
| Sign up | `SignupPage.handleSubmit` | `signup(u, p, p2)` | POST `/signup/` | `SignupAPI.post` | `SignupSerializer` | Toast + navigate to `/login`; on 400 show `username`/`password` errors |
| Log out | `ProfilePage.handleLogout` | `logout()` | POST `/logout/` | `LogoutAPI.post` | `RefreshToken(...).blacklist()` | Ignored; tokens and cache cleared regardless |
| Load profile | `useQuery(["currentUser"])`, `useQuery(["profileBalance"])` | `getCurrentUser`, `getProfileBalance` | GET `/protected/`, GET `/profile/balance/` | `protected_view`, `profile_balance_view` | — | Username; balance cards; pending list |
| List contacts | `useQuery(["contacts"])` | `getContacts` | GET `/contacts/` | `contact_list` | `ContactSerializer(many=True)` | Contact rows |
| Add contact | `ContactsPage.handleCreate` | `createContact(name.trim())` | POST `/contacts/` | `contact_list` | `ContactSerializer` + `save(owner=…)` | Invalidate `["contacts"]` |
| Rename contact | `handleUpdate(id)` | `updateContact` | PATCH `/contacts/:id/` | `contact_detail` | `ContactSerializer(partial=True)` | Invalidate `["contacts"]` |
| Delete contact | `handleDelete(id)` | `deleteContact` | DELETE `/contacts/:id/` | `contact_detail` | split existence check | 204 → invalidate; 400 → error dialog |
| Open contact | `useQuery(["contactBalance", id, showSettled])` | `getBalance(id, showSettled)` | GET `/contacts/:id/balance/?settled=` | `balance_view` | `contact_ledger`, `ledger_balance` | Balance card + rows |
| Settle (contact page) | `handleSettleAmount` / `handleSettleCompletely` | `settleSplit` / `settleIndividualTransaction` (or `…Completely`) | POST `/transaction-splits/:id/settle/` or `/individual-transactions/:id/settle/` | `settle_split_view` / `settle_individual_transaction_view` | — | Invalidate 4 key prefixes |
| Settle everything | `handleSettleAll` | `settleContactBalance(id)` | POST `/contacts/:id/settle-all/` | `settle_contact_view` | `contact_ledger`, bulk `update()` | Invalidate |
| Add lend/borrow | `handleCreateIndividualTransaction` | `createIndividualTransaction` | POST `/contacts/:id/individual-transactions/` | `individual_transaction_list` | `IndividualTransactionSerializer` | Invalidate |
| Delete lend/borrow | `handleDeleteIndividualTransaction` | `deleteIndividualTransaction` | DELETE `/individual-transactions/:id/` | `delete_individual_transaction_view` | — | Invalidate |
| Share statement | `ShareStatementSheet` `useQuery` | `getStatement(id, {status, from, to})` | GET `/contacts/:id/statement/?…` | `statement_view` | `contact_ledger`, `ledger_balance` | Text + PNG built in the browser |
| List transactions | `useQuery(["transactions"])` | `getTransactions` | GET `/transactions/` | `transaction_list` | `get_user_transactions`, `TransactionSerializer(many=True)` | Rows grouped by day |
| Create transaction | `CreateTransactionModal.handleCreateTransaction` | `createTransaction(payload)` | POST `/transactions/` | `transaction_list` | `TransactionSerializer.validate` + `create` | Close modal; invalidate in background |
| Open transaction | `useQuery(["transaction", id])` | `getTransaction(id)` | GET `/transactions/:id/` | `transaction_detail` | `TransactionSerializer` | Summary + splits |
| Settle (detail page) | `handleSettleAmount` etc. | `settleSplit` etc. | POST `/transaction-splits/:id/settle/` | `settle_split_view` | — | Invalidate |
| Edit transaction | `EditTransactionModal.handleSave` | `updateTransaction(id, payload)` | PATCH `/transactions/:id/` | `transaction_detail` | `TransactionSerializer.validate` + `update` | `setQueryData(["transaction", id])` + invalidate |
| Delete transaction | `confirmDelete(id)` | `deleteTransaction(id)` | DELETE `/transactions/:id/` | `transaction_detail` | `.delete()` (splits cascade) | Toast; navigate to list |

## 4. Endpoints the frontend never calls

| Endpoint | Status |
|---|---|
| `GET /contacts/:id/` | Service `getContact` exists but has no caller (contact name comes from `/balance/`) |
| `GET /contacts/:id/individual-transactions/` | No service function; rows come from `/balance/` |
| `/admin/` | Used directly in a browser by staff, not by the app |

## 5. What breaks the connection (and the error you will see)

| Cause | Symptom in the browser |
|---|---|
| `NEXT_PUBLIC_API_URL` missing at build time | Requests go to a relative URL on the Vercel domain → 404 HTML, `response.data` is not JSON |
| Frontend origin not in `CORS_ALLOWED_ORIGINS` | Console: "blocked by CORS policy"; Axios sees a network error with no `response` |
| Backend host not in `ALLOWED_HOSTS` | 400 Bad Request (Django `DisallowedHost`) |
| Access expired and refresh rejected | Hard redirect to `/login` |
| Render service asleep (cold start) *(inferred)* | Slow first request or 5xx/timeout; since `67599a7` the session is kept |

Detailed fixes: [12_TESTING_AND_DEBUGGING/06_COMMON_ERRORS_AND_SOLUTIONS.md](../12_TESTING_AND_DEBUGGING/06_COMMON_ERRORS_AND_SOLUTIONS.md).

## Related chapters
- [06_FRONTEND/04_SERVICES_AND_API_ABSTRACTION.md](../06_FRONTEND/04_SERVICES_AND_API_ABSTRACTION.md)
- [14_APPENDICES/01_API_ENDPOINT_REFERENCE.md](../14_APPENDICES/01_API_ENDPOINT_REFERENCE.md)
