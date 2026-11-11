# 03 — Frontend Architecture

> **Module:** 02 System Architecture · **Source files:** `frontend/app/**`, `frontend/components/**`, `frontend/services/**`, `frontend/lib/**`, `frontend/hooks/**`
> Deep dives: [06_FRONTEND](../06_FRONTEND/01_FRONTEND_FILE_TREE.md)

---

## 1. Component tree at runtime

What React actually renders when you open `/transactions`:

```mermaid
flowchart TD
    RL["RootLayout · app/layout.tsx<br/>(server component)<br/>html, body, fonts, metadata"]
    P["Providers · app/providers.tsx<br/>'use client'"]
    QCP["QueryClientProvider"]
    T["Toaster (toast stack)"]
    DT["ReactQueryDevtools"]
    ML["MainLayout · app/(main)/layout.tsx"]
    FP["FetchProgress"]
    VT["ViewTransition"]
    BN["BottomNav"]
    PG["TransactionsPage · app/(main)/transactions/page.tsx"]
    PH["PageHeader"]
    LIST["Grouped transaction rows"]
    FAB["FAB"]
    CTM["CreateTransactionModal (when open)"]
    SORT["Sheet: Sort by"]

    RL --> P --> QCP
    QCP --> ML
    QCP --> T
    QCP --> DT
    ML --> FP
    ML --> VT --> PG
    ML --> BN
    PG --> PH
    PG --> LIST
    PG --> FAB
    PG --> CTM
    PG --> SORT
```

**What to notice:**
- The root layout is a **server component** (no `"use client"`), but everything that needs browser features sits under `Providers`, which *is* a client component. That boundary is where React starts running in the browser.
- `QueryClientProvider` wraps **everything**, so any page or component can call `useQuery`.
- `Toaster` is mounted once, globally. Any file can call `toast.success(...)` without passing anything down.
- `(auth)` pages (login, signup) do not go through `MainLayout`, so they have no bottom navigation.

## 2. Layered view

```mermaid
flowchart LR
    subgraph L1["1 · Routes (app/)"]
        direction TB
        R1["(auth)/login, signup"]
        R2["(main)/contacts, contacts/[id]"]
        R3["(main)/transactions, transactions/[id]"]
        R4["(main)/profile"]
    end
    subgraph L2["2 · Feature components"]
        direction TB
        C1["CreateTransactionModal"]
        C2["EditTransactionModal"]
        C3["ShareStatementSheet"]
        C4["ContactBalanceList"]
    end
    subgraph L3["3 · UI kit + hooks"]
        direction TB
        U1["Button, Input, Sheet, Dialog,<br/>Segmented, Toast, AmountKeypad, …"]
        U2["usePresence, useScrollLock,<br/>useRetained, useScrolled"]
    end
    subgraph L4["4 · Data"]
        direction TB
        D1["TanStack Query"]
        D2["services/*.ts"]
        D3["lib/api.ts"]
    end
    L1 --> L2 --> L3
    L1 --> L4
    L2 --> L4
    D1 --> D2 --> D3
```

**What to notice:** arrows only point downwards. UI primitives never import services; services never import components. That one-way dependency is what keeps the code changeable.

## 3. Route → component → service map

| Route | Main component(s) | Data read (query key → service) | Data written (service) |
|---|---|---|---|
| `/` | `Home`, `AuthShell` | — (checks `localStorage`) | — |
| `/login` | `LoginPage` | — | `login` |
| `/signup` | `SignupPage` | — | `signup` |
| `/contacts` | `ContactsPage` | `["contacts"]` → `getContacts` | `createContact`, `updateContact`, `deleteContact` |
| `/contacts/[id]` | `ContactProfilePage`, `ShareStatementSheet` | `["contactBalance", id, showSettled]` → `getBalance`; `["contactBalance", id, "statement", …]` → `getStatement` | settle/unsettle split & individual, `createIndividualTransaction`, `deleteIndividualTransaction`, `settleContactBalance` |
| `/transactions` | `TransactionsPage`, `CreateTransactionModal` | `["transactions"]` → `getTransactions`; modal: `["currentUser"]`, `["contacts"]` via `fetchQuery` | `createTransaction`, `createContact` |
| `/transactions/[id]` | `TransactionDetailPage`, `EditTransactionModal` | `["transaction", id]` → `getTransaction`; modal: same + `["currentUser"]`, `["contacts"]` | `settleSplit`, `settleSplitCompletely`, `unsettleSplit`, `deleteTransaction`, `updateTransaction`, `createContact` |
| `/profile` | `ProfilePage`, `ContactBalanceList` | `["currentUser"]` → `getCurrentUser`; `["profileBalance"]` → `getProfileBalance` | `logout` |
| `/offline` | `OfflinePage` | — | — |

## 4. Where each kind of state lives

| State | Lives in | Example | Survives reload? |
|---|---|---|---|
| Server data | TanStack Query cache (memory) | contacts list, balances | No (refetched) |
| Form input, open/closed sheets, sort and search | `useState` inside the page/component | `searchQuery`, `showSort`, `settleAmount` | No |
| Auth tokens | `localStorage` | `access`, `refresh` | **Yes** |
| Toast messages | Module-level array in `components/ui/Toast.tsx`, read with `useSyncExternalStore` | "Transaction deleted" | No |
| Scroll-lock counter | Module-level `lockCount` in `hooks/useOverlay.ts` | nested sheets | No |
| Precached app files | Service worker cache | JS/CSS chunks, `/offline` | Yes |

> **Why it matters:** there is no global store such as Redux. That is deliberate in effect, if not documented: server data has TanStack Query, and the remaining state is local to one screen. When you need "global" state, first ask whether it is really server data.

## 5. Client vs server components

Verified (code): every page and feature component starts with `"use client"` **except**:

| File | Why it can be a server component |
|---|---|
| `app/layout.tsx` | Only renders `<html>`, fonts, metadata and `<Providers>` |
| `app/(main)/layout.tsx` | Only arranges children; its children are client components |
| `app/offline/page.tsx` | Static content |
| `components/auth/AuthShell.tsx`, `Card`, `Avatar`, `EmptyState`, `Spinner`, `Logo`, `Button`, `Input` | No hooks that need the browser (they are imported *into* client components, so they run on the client there anyway) |

Pages are client components because they read `localStorage` (through the Axios interceptor), use `useQuery`, `useState` and `useRouter`. **Consequence:** the HTML sent by Vercel contains loading skeletons, not data; data always arrives afterwards via the API. See [06_FRONTEND/02_NEXTJS_APP_ROUTER.md](../06_FRONTEND/02_NEXTJS_APP_ROUTER.md).

## 6. Design system

All colours, radii, shadows, motion timings and z-indexes are CSS custom properties in [globals.css](../../frontend/app/globals.css), exposed to Tailwind through `@theme inline`:

```css
/* frontend/app/globals.css */
:root {
    --sp-bg: #2C302E;
    --sp-primary: #677DB7;
    --sp-success: #9AE19D;
    --sp-danger: #F28B82;
    /* … */
    --z-sheet: 110;
    --z-dialog: 120;
    --z-toast: 200;
}
@theme inline {
    --color-sp-bg: var(--sp-bg);   /* enables classes like bg-sp-bg */
    /* … */
}
```

That is why the code uses classes like `bg-sp-card`, `text-sp-danger`, `rounded-sp-lg`, `z-(--z-sheet)`. The statement PNG renderer even reads these variables at runtime with `getComputedStyle` so the image matches the theme.

## Related chapters
- [06_FRONTEND/03_COMPONENTS_STATE_PROPS_AND_HOOKS.md](../06_FRONTEND/03_COMPONENTS_STATE_PROPS_AND_HOOKS.md)
- [06_FRONTEND/06_TANSTACK_QUERY_AND_CACHE.md](../06_FRONTEND/06_TANSTACK_QUERY_AND_CACHE.md)
- [05_FRONTEND_BACKEND_CONNECTION.md](05_FRONTEND_BACKEND_CONNECTION.md)
