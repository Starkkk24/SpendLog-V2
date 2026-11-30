# 08 — Error Handling

> **Module:** 06 Frontend (with the backend side for context) · **Source files:** pages under `app/`, [lib/api.ts](../../frontend/lib/api.ts), [EditTransactionModel.tsx](../../frontend/components/transactions/EditTransactionModel.tsx)

---

## 1. Where an error can come from

| Origin | Example | What the frontend receives |
|---|---|---|
| Network | Offline phone; Render asleep/timeout; CORS rejection | `AxiosError` with **no** `response` |
| 5xx | Unhandled exception (F2; F3/F4 fixed in `646b8bd`), Render 502 during deploy | `response.status >= 500`, body may be HTML |
| 401 | Expired/invalid token | Handled by the interceptor first (§2) |
| 403 | Settling someone else's split | `{"error": "…"}` |
| 404 | Unknown or foreign id | `{"detail": "No Contact matches the given query."}` or `{"error": "… not found."}` |
| 400 | Validation | `{"field": ["…"]}`, `{"field": "…"}` or `{"error": "…"}` |
| Client code | Bug in a component | A thrown JavaScript error |

## 2. Layer 1 — the interceptor handles 401 globally

Pages never see a 401 that could be fixed by refreshing. They see either the successful retry, or a rejection after the interceptor has already redirected to `/login` (or decided to keep the session on a 5xx/network refresh failure). See [05_AXIOS_CLIENT_AND_INTERCEPTORS.md](05_AXIOS_CLIENT_AND_INTERCEPTORS.md).

## 3. Layer 2 — TanStack Query for reads

`useQuery` catches the rejection, retries once (`retry: 1`), then sets `isError`. Each page renders an error state:

| Page | Error UI | Recovery |
|---|---|---|
| Contacts | "Failed to load contacts." + **Retry** | `invalidateQueries(["contacts"])` |
| Transactions | "Failed to load transactions" + **Retry** | `refetch()` |
| Transaction detail | "Transaction not found" + Back + **Try again** | `refetch()` |
| Contact detail | "Failed to load contact." + **Retry** | `refetch()` |
| Profile | "Failed to load profile." + **Logout** | Logout always works, even with the API down (`cd0a08b`) |
| Statement sheet | Error + **Retry** | `refetch()` |

Note: a 404 for a foreign transaction and a network failure look the same on the detail page ("Transaction not found"); the **Try again** button only appears when `isError` is true.

## 4. Layer 3 — handlers for writes

Writes are plain `try/catch` around a service call. The quality of user feedback varies:

| Handler | On failure | User sees |
|---|---|---|
| Contacts `handleDelete` | reads `error.response.data.error` | **Dialog** "Cannot Delete Contact" with the backend message |
| Contacts `handleCreate`, `handleUpdate` | `console.error` | nothing (F9) |
| Detail `confirmDelete` | `toast.error("Couldn't delete the transaction")` | toast |
| Detail / contact settle & unsettle | `console.error` | nothing — the sheet stays open (F9) |
| Contact `handleCreateIndividualTransaction` | `error.response.data.error \|\| "Failed to create transaction."` | message in the sheet. Serializer errors (`{"amount": [...]}`) have no `error` key, so the generic text appears |
| Contact `handleSettleAll`, `handleDeleteIndividualTransaction` | `console.error` | nothing |
| Create modal `handleCreateTransaction` | client checks → `toast.error`; server errors → `console.error` | toast for client checks only (F8) |
| Edit modal `handleSave` | `apiError(response.data)` | readable message in the modal |
| Signup | maps `username[0]`, `password[0]` | messages under fields |
| Login | `toast.error("Invalid username or password")` for any error | toast (likely wiped by a reload, F19) |
| Share statement copy/share | `toast.error(...)`; ignores `AbortError` (user closed the share sheet) | toast |

### The best pattern in the codebase: `apiError`

```ts
// EditTransactionModel.tsx:137-161
function apiError(data: unknown): string | null {
    if (typeof data === "string") return data;
    if (Array.isArray(data)) {
        return data.map(apiError).filter((m): m is string => Boolean(m)).join(" ") || null;
    }
    if (data && typeof data === "object") {
        const messages = Object.entries(data as Record<string, unknown>)
            .map(([field, value]) => {
                const message = apiError(value);
                return message ? `${field}: ${message}` : null;
            })
            .filter((m): m is string => Boolean(m));
        return messages.join(" ") || null;
    }
    return null;
}
```

It walks any DRF error shape recursively — strings, lists, nested objects — and produces one readable line. Moving it to `lib/` and using it in every catch block would close most of the F9 gaps in one change.

## 5. Distinguishing error kinds in code

```ts
import axios from "axios";

try { await someService(); }
catch (error) {
    if (axios.isAxiosError(error)) {
        if (!error.response) { /* network / CORS / timeout */ }
        else if (error.response.status >= 500) { /* server problem — try again later */ }
        else { /* 4xx — show error.response.data */ }
    } else {
        /* a bug in our own code */
    }
}
```

This is exactly the distinction `lib/api.ts` makes for refresh failures (`status !== undefined && status < 500`).

## 6. Things not handled

| Gap | Note |
|---|---|
| No React error boundary (`error.tsx`) | A rendering bug shows Next.js's default error screen |
| No request timeout | A hung request leaves spinners forever |
| No global "you are offline" banner | The service worker only covers full navigations (`/offline`) |
| No error reporting service | Errors exist only in the user's console and Render's logs |

## Related chapters
- [04_BACKEND/09_REQUEST_RESPONSE_HANDLING.md](../04_BACKEND/09_REQUEST_RESPONSE_HANDLING.md)
- [12_TESTING_AND_DEBUGGING/06_COMMON_ERRORS_AND_SOLUTIONS.md](../12_TESTING_AND_DEBUGGING/06_COMMON_ERRORS_AND_SOLUTIONS.md)
