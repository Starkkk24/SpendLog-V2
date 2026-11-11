# 04 — Services and API Abstraction

> **Module:** 06 Frontend · **Source files:** [services/auth.ts](../../frontend/services/auth.ts), [services/contacts.ts](../../frontend/services/contacts.ts), [services/transactions.ts](../../frontend/services/transactions.ts), [services/balance.ts](../../frontend/services/balance.ts)

---

## 1. Why API calls live in `services/`

Without a service layer, every component would write things like:

> *Illustrative example — not SpendLog code.*
> ```tsx
> const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/contacts/${id}/balance/?settled=${s}`, {
>     headers: { Authorization: `Bearer ${localStorage.getItem("access")}` },
> });
> if (!res.ok) { /* refresh? redirect? */ }
> const data = await res.json();
> ```

That repeats the base URL, the header, error handling and the refresh logic in every file — exactly what `CODEBASE_STATE.md` recorded for the original signup page. SpendLog instead has:

```text
Component  →  service function (one per endpoint)  →  api (Axios instance)  →  Django
```

| Benefit | Example |
|---|---|
| One place knows each URL | Renaming `/contacts/<id>/balance/` means editing `getBalance` only |
| Components read like intentions | `await settleContactBalance(contactId)` |
| Auth handled once | Every service uses `api`, which adds the token and refreshes |
| Easy to mock in tests | Replace `services/contacts` in a test (no frontend tests exist yet) |

## 2. Every service function

### `services/auth.ts`

| Function | HTTP | Endpoint | Body | Returns | Side effects | Used by |
|---|---|---|---|---|---|---|
| `login(username, password)` | POST | `/login/` | `{username, password}` | `{access, refresh}` | **writes both tokens to `localStorage`** | login page |
| `logout()` | POST | `/logout/` | `{refresh}` (only if one exists) | `undefined` | **always removes both tokens**; swallows request errors | profile page, dashboard |
| `signup(username, password, password2)` | POST | `/signup/` | `{username, password, password2}` | `{message}` | — | signup page |
| `getProtectedData()` | GET | `/protected/` | — | `{message, id, user}` | — | dashboard (legacy) |
| `getCurrentUser()` | GET | `/protected/` | — | `{message, id, user}` | — | profile, both modals, legacy pages |

### `services/contacts.ts`

| Function | HTTP | Endpoint | Body | Returns | Used by |
|---|---|---|---|---|---|
| `getContacts()` | GET | `/contacts/` | — | `Contact[]` | contacts page; modals via `fetchQuery` |
| `getContact(id)` | GET | `/contacts/:id/` | — | `Contact` | **unused** |
| `createContact(name)` | POST | `/contacts/` | `{name}` | `Contact` | contacts page; both modals (inline "+ New contact") |
| `updateContact(id, name)` | PATCH | `/contacts/:id/` | `{name}` | `Contact` | contacts page |
| `deleteContact(id)` | DELETE | `/contacts/:id/` | — | `""` (204) | contacts page |

### `services/transactions.ts`

| Function | HTTP | Endpoint | Body | Used by |
|---|---|---|---|---|
| `getTransactions()` | GET | `/transactions/` | — | transactions page |
| `getTransaction(id)` | GET | `/transactions/:id/` | — | detail page; edit modal |
| `createTransaction(data)` | POST | `/transactions/` | `{payer_user, payer_contact, total_amount, note, transaction_datetime, splits[]}` | create modal; legacy new page |
| `updateTransaction(id, data)` | PATCH | `/transactions/:id/` | same shape (always all fields) | edit modal; legacy edit page |
| `deleteTransaction(id)` | DELETE | `/transactions/:id/` | — | detail page |
| `settleSplit(splitId, amount)` | POST | `/transaction-splits/:id/settle/` | `{amount}` (a JS number) | detail page, contact page |
| `settleSplitCompletely(splitId)` | POST | same | `{complete: true}` | detail page, contact page |
| `unsettleSplit(splitId)` | POST | `/transaction-splits/:id/unsettle/` | — | detail page, contact page |
| `createIndividualTransaction(contactId, data)` | POST | `/contacts/:id/individual-transactions/` | `{direction, amount, note, transaction_datetime}` | contact page |
| `settleIndividualTransaction(id, amount)` | POST | `/individual-transactions/:id/settle/` | `{amount}` | contact page |
| `settleIndividualTransactionCompletely(id)` | POST | same | `{complete: true}` | contact page |
| `unsettleIndividualTransaction(id)` | POST | `/individual-transactions/:id/unsettle/` | — | contact page |
| `deleteIndividualTransaction(id)` | DELETE | `/individual-transactions/:id/` | — (returns nothing) | contact page |

### `services/balance.ts`

| Function | HTTP | Endpoint | Params | Used by |
|---|---|---|---|---|
| `getBalance(contactId, settled)` | GET | `/contacts/:id/balance/?settled=true\|false` | built into the URL string | contact page |
| `settleContactBalance(contactId)` | POST | `/contacts/:id/settle-all/` | — | contact page |
| `getProfileBalance()` | GET | `/profile/balance/` | — | profile page |
| `getStatement(contactId, {status, from?, to?})` | GET | `/contacts/:id/statement/` | Axios `params` option (URL-encoded automatically; `undefined` values omitted) | `ShareStatementSheet` |

## 3. Anatomy of a service function

```ts
// services/transactions.ts:53-67
export async function createTransaction(data: {
    payer_user: number | null;
    payer_contact: number | null;
    total_amount: string;
    note: string;
    transaction_datetime: string;
    splits: { user: number | null; contact: number | null; amount: string; }[];
}) {
    const response = await api.post("/transactions/", data);
    return response.data;
}
```

| Element | Meaning |
|---|---|
| `export async function` | Importable; returns a Promise |
| Typed parameter | TypeScript checks every caller sends the right shape (the *request* side is well typed) |
| `api.post(url, data)` | Axios serializes `data` to JSON and sets `Content-Type: application/json` |
| `return response.data` | Callers get the parsed body, not the Axios response object |
| No `try/catch` | Errors propagate to the caller, who decides how to show them |
| No return type | The *response* is `any` — callers add types like `useQuery<Transaction[]>` |

## 4. Error behaviour

Services never catch errors, except `logout()`. A failed request rejects with an `AxiosError` whose interesting parts are:

| Property | Content |
|---|---|
| `error.response.status` | HTTP status (missing for network errors) |
| `error.response.data` | The JSON error body: `{"error": …}`, `{"detail": …}` or `{"field": [...]}` |
| `error.config` | The request (URL, method, headers) |

How pages read them: [08_ERROR_HANDLING.md](08_ERROR_HANDLING.md).

## 5. Gaps worth knowing

| Gap | Consequence | Improvement |
|---|---|---|
| Response types are declared per page, not in services | The same `Transaction` type is redeclared in 3+ files, with drift (F13) | A `types/api.ts` with shared types, returned from services: `Promise<Transaction[]>` |
| `getProtectedData` and `getCurrentUser` are identical | Two query keys (`["protectedData"]`, `["currentUser"]`) cache the same data | Remove the legacy one |
| Settle amount sent as a JS `number` | `Number("10.1")` is fine for 2-decimal values, but strings would match the rest of the API | Send the typed string |

## Related chapters
- [05_AXIOS_CLIENT_AND_INTERCEPTORS.md](05_AXIOS_CLIENT_AND_INTERCEPTORS.md)
- [02_SYSTEM_ARCHITECTURE/05_FRONTEND_BACKEND_CONNECTION.md](../02_SYSTEM_ARCHITECTURE/05_FRONTEND_BACKEND_CONNECTION.md)
