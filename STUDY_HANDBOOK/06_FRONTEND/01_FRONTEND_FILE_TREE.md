# 01 — Frontend File Tree and Responsibilities

> **Module:** 06 Frontend · **Source:** `frontend/` · The complete annotated tree is in [02_SYSTEM_ARCHITECTURE/02_COMPLETE_REPOSITORY_FILE_TREE.md](../02_SYSTEM_ARCHITECTURE/02_COMPLETE_REPOSITORY_FILE_TREE.md); this chapter is a map of *responsibilities* and sizes.

---

## 1. Folders and what belongs in each

| Folder | Responsibility | Rule of thumb |
|---|---|---|
| `app/` | Routes, layouts, global providers, PWA files | One folder per URL; `page.tsx` is the screen |
| `components/ui/` | Reusable primitives with no knowledge of SpendLog's data | Could be copied to another project |
| `components/<feature>/` | Feature-specific building blocks | Know about SpendLog concepts (transactions, statements) |
| `components/navigation/` | App chrome (tab bar, headers, progress bar) | |
| `hooks/` | Custom React hooks | Start with `use` |
| `lib/` | Non-React helpers: HTTP client, formatting, date conversion, image rendering | No JSX |
| `services/` | One function per backend endpoint | Only place that knows URLs |
| `public/` | Files served as-is at the site root | `public/icons/icon-192.png` → `/icons/icon-192.png` |

## 2. Sizes (lines, `wc -l`)

| File | Lines | Notes |
|---|---|---|
| `components/transactions/CreateTransactionModal.tsx` | 2,356 | Payer, keypad, participants, 3 split modes, inline contact creation |
| `app/(main)/transactions/[id]/edit/page.tsx` | 2,100 | Legacy full-page editor (unlinked) |
| `components/transactions/EditTransactionModel.tsx` | 1,926 | Settlement-aware edit modal |
| `app/(main)/contacts/[id]/page.tsx` | 1,023 | Contact balance and ledger |
| `app/(main)/transactions/new/page.tsx` | 770 | Legacy full-page create form (unlinked) |
| `components/ui/AmountKeypad.tsx` | 612 | Calculator keypad + `calculateExpression` |
| `app/(main)/transactions/[id]/page.tsx` | 499 | Transaction detail |
| `app/(main)/contacts/page.tsx` | 418 | Contacts list |
| `app/(main)/transactions/page.tsx` | 372 | Transactions list |
| `components/contacts/ShareStatementSheet.tsx` | 291 | Statement sharing |
| `app/(main)/profile/page.tsx` | 273 | Profile |
| everything else | < 200 each | |

About 2,900 of the ~13,100 frontend lines are the three legacy pages (`dashboard`, `transactions/new`, `transactions/[id]/edit`). The create and edit modals also duplicate logic with each other — for example two different expression evaluators (`evaluateExpression` in the create modal, `calculateExpression` exported by `AmountKeypad` and used by the edit modal) and two equal-split helpers. The large files mix state management, calculations and JSX in one component, which is the main maintainability cost of the frontend.

## 3. Dependency direction

```mermaid
flowchart TD
    app["app/ (pages, layouts)"] --> comp["components/ (feature)"]
    app --> ui["components/ui"]
    comp --> ui
    app --> hooks
    comp --> hooks
    ui --> hooks
    app --> services
    comp --> services
    app --> lib
    comp --> lib
    ui --> lib
    services --> api["lib/api.ts"]
```

Verified (code): no `services/` file imports a component; no `components/ui/` file imports a service. The only `lib` → `services` import is a *type* (`lib/statement.ts` imports `type StatementStatus` from `services/balance`).

## 4. The `@/` alias

```json
// frontend/tsconfig.json
"paths": { "@/*": ["./*"] }
```

`import api from "@/lib/api"` means `frontend/lib/api.ts`, wherever the importing file is. It avoids `../../../lib/api`.

## 5. Legacy files you can ignore (for now)

| File | Replaced by | Since |
|---|---|---|
| `app/(main)/dashboard/page.tsx` | Bottom navigation + `/transactions` landing | 2026-10-03 (UI 1.0) |
| `app/(main)/transactions/new/page.tsx` | `CreateTransactionModal` | 2026-10-03 |
| `app/(main)/transactions/[id]/edit/page.tsx` | `EditTransactionModal` | 2026-10-13 |
| `public/file.svg`, `globe.svg`, `next.svg`, `vercel.svg`, `window.svg` | — (create-next-app defaults, unused) | — |
| `services/auth.ts` `getProtectedData` | `getCurrentUser` (identical request) | — |
| `services/contacts.ts` `getContact` | — (no caller) | — |

They still compile, still pass type-checking, and the two legacy pages produce one ESLint error between them. Deleting them would remove ~2,900 lines.

## Related chapters
- [02_NEXTJS_APP_ROUTER.md](02_NEXTJS_APP_ROUTER.md)
- [02_SYSTEM_ARCHITECTURE/03_FRONTEND_ARCHITECTURE.md](../02_SYSTEM_ARCHITECTURE/03_FRONTEND_ARCHITECTURE.md)
