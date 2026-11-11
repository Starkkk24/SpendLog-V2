# 03 — Components, State, Props and Hooks

> **Module:** 06 Frontend · **Source files:** `frontend/components/**`, `frontend/hooks/**` · **Prerequisites:** [03_FOUNDATION_CONCEPTS/05_JAVASCRIPT_TYPESCRIPT_AND_REACT.md](../03_FOUNDATION_CONCEPTS/05_JAVASCRIPT_TYPESCRIPT_AND_REACT.md)

---

## 1. The UI kit (`components/ui`)

| Component | Props (main) | What it does | Notable technique |
|---|---|---|---|
| `Button` | `variant` (primary/secondary/ghost/danger), `size` (sm/md/lg), `loading`, `block`, + all `<button>` props | Styled button; shows a `Spinner` when `loading` | `forwardRef`; the label stays in the layout (invisible) while loading so the width never jumps; `disabled={disabled \|\| loading}` |
| `Input` | `invalid`, + all `<input>` props | Styled input | `aria-invalid` for accessibility |
| `Field` | `label`, `error`, `hint`, `children: (id) => ReactNode` | Label + input + message | **Render prop**: `children` is a function receiving a `useId()` id so the `<label htmlFor>` matches the input |
| `PasswordInput` | `visible`, `onToggle`, `invalid` | Input with show/hide eye button | Parent owns `visible` state |
| `Sheet` | `open`, `onClose`, `title`, `children` | Bottom sheet on phones, centred panel on larger screens | `createPortal` to `document.body`; `usePresence` for exit animation; `useScrollLock`; `useEscape`; focuses itself on open |
| `Dialog` | `open`, `onClose`, `title`, `description`, `actions` | Confirmation dialog (`role="alertdialog"`) | Same hooks as `Sheet` |
| `Segmented` | `value`, `options: [value, label][]`, `onChange` | Pill toggle with sliding indicator | **Generic** `Segmented<T extends string>` — TypeScript knows `onChange` receives exactly one of the option values |
| `Toast` / `toast()` / `Toaster` | — | Global notifications | A tiny external store + `useSyncExternalStore` (§4) |
| `AmountKeypad` | `value`, `onChange`, `onConfirm`, `confirmLabel`, `disabled` | Calculator keypad producing an expression string | Exports `calculateExpression` |
| `Avatar` | `name` | Initials in a coloured circle | Colour picked from a hash of the name, so a person always gets the same colour |
| `Card`, `EmptyState`, `Spinner`, `Logo` | — | Presentational | |
| `FAB` | `label`, `onClick` | Floating action button that collapses to an icon while scrolling down | `useScrollingDown` |
| `Skeleton`, `ListSkeleton`, `CardSkeleton`, `DelayedSkeleton` | — | Loading placeholders | `DelayedSkeleton` waits 150 ms before showing |

## 2. Props: data down, events up

Example — the profile page and `ContactBalanceList`:

```tsx
// app/(main)/profile/page.tsx (parent owns the state)
const [balanceFilter, setBalanceFilter] = useState<BalanceFilter>("all");
...
<ContactBalanceList
    contacts={contactBalances}          // data down
    filter={balanceFilter}              // data down
    onFilterChange={setBalanceFilter}   // event up
/>
```

```tsx
// components/profile/ContactBalanceList.tsx (child is stateless)
export default function ContactBalanceList({ contacts, filter, onFilterChange }: ContactBalanceListProps) {
    const lent = contacts.filter((contact) => contact.balance > 0);
    const borrowed = contacts.filter((contact) => contact.balance < 0);
    const shown = filter === "lent" ? lent : filter === "borrowed" ? borrowed : contacts;
    ...
    <Segmented value={filter} options={[...]} onChange={onFilterChange} />
```

Why the parent owns `balanceFilter`: tapping the "Lent" or "Borrowed" summary cards on the profile page also changes the filter (`showPending("lent")`) and scrolls to the list. State lives at the lowest component that every user of it can reach — here, the page. This is called **lifting state up**.

## 3. State inventory of a big page

`app/(main)/contacts/[id]/page.tsx` holds 19 `useState` hooks plus one query. Grouped:

| Group | State | Purpose |
|---|---|---|
| Server data | `useQuery(["contactBalance", id, showSettled])` | balance + rows |
| View options | `showSettled`, `sortBy`, `showSort`, `searchQuery`, `showSearch` | tab, sort, search |
| Settle sheet | `settleTransaction`, `settleAmount` | which row, typed amount |
| Lend/borrow form | `showIndividualForm`, `individualDirection`, `individualAmount`, `individualNote`, `individualDateTime`, `savingIndividual`, `individualError` | the "Add Transaction" sheet |
| Delete dialog | `deleteIndividualId`, `deletingIndividual` | confirm + progress |
| Settle-all dialog | `showSettleAll`, `settlingAll` | confirm + progress |
| Share sheet | `showShare` | open/closed |

Derived values are **computed during render**, not stored: `filteredTransactions`, `sortedTransactions`, the day `groups`. Storing them in state would risk them getting out of sync with the data.

## 4. A store outside React: the toast system

```tsx
// components/ui/Toast.tsx (condensed)
let items: ToastItem[] = [];                       // lives in the module, not in a component
const listeners = new Set<() => void>();
function emit() { listeners.forEach((l) => l()); }

function show(message, variant = "info", duration = 3200, action?) {
    const id = nextId++;
    items = [...items.slice(-2), { id, message, variant, action, leaving: false }];   // keep at most 3
    emit();
    setTimeout(() => dismiss(id), duration);
}

export const toast = Object.assign(show, {
    success: (m) => show(m, "success"),
    error:   (m) => show(m, "error", 4200),
    info:    (m) => show(m, "info"),
    action:  (m, action) => show(m, "info", 5000, action),
});

export function Toaster() {
    const toasts = useSyncExternalStore(subscribe, getSnapshot, () => emptySnapshot);
    ...
}
```

Any file can call `toast.success("Transaction deleted")` — even outside components. `useSyncExternalStore` re-renders `Toaster` whenever `emit()` runs. A new array is created on every change (`items = [...]`), which is how React notices the change. The third argument (`() => emptySnapshot`) is what the server render uses.

`toast.action(...)` doubles as a confirmation: the transaction detail page asks "Delete this transaction and all its splits?" with a red **Delete** button inside the toast.

## 5. Custom hooks

### `usePresence(open, exitMs = 220)` — keep an overlay mounted while it animates out

```ts
// hooks/useOverlay.ts:9-25
export function usePresence(open: boolean, exitMs = 220) {
    const [mounted, setMounted] = useState(open);
    if (open && !mounted) setMounted(true);     // mount immediately (state adjusted during render)
    const closing = mounted && !open;
    useEffect(() => {
        if (!closing) return;
        const timer = setTimeout(() => setMounted(false), exitMs);
        return () => clearTimeout(timer);
    }, [closing, exitMs]);
    return { mounted, closing };
}
```

| `open` | `mounted` | `closing` | Rendered |
|---|---|---|---|
| false | false | false | nothing |
| true | true | false | entry animation |
| false (just closed) | true | **true** | exit animation for 220 ms |
| false (after timer) | false | false | nothing |

### `useScrollLock(active)` — nested-safe body scroll lock
A module-level `lockCount`; the first lock sets `body.style.overflow = "hidden"`, the last unlock clears it. A sheet opened from inside another sheet does not unlock the page early.

### `useEscape(active, onEscape)` — close on the Escape key.

### `useRetained(value)` — show the last non-null value while closing

```ts
export function useRetained<T>(value: T | null): T | null {
    const [retained, setRetained] = useState(value);
    if (value !== null && value !== retained) setRetained(value);
    return value ?? retained;
}
```

Used by the Settle sheets: `closeSettleModal()` sets `settleSplitId` to `null` immediately, but the sheet still animates out for 220 ms and must keep showing the remaining amount. `useRetained(settleSplitId)` returns the previous id during that time.

### `useScrolled(threshold)` / `useScrollingDown(tolerance)`
Scroll listeners (`{ passive: true }` for performance) that drive the `PageHeader` blur and the `FAB` collapse.

## 6. Feature components

| Component | Receives | Returns to parent | Data access |
|---|---|---|---|
| `CreateTransactionModal` | `onClose`, `onCreated` | calls `onCreated()` then `onClose()` after a successful POST | `queryClient.fetchQuery` for user + contacts; `createContact`, `createTransaction` |
| `EditTransactionModal` | `transactionId`, `onClose`, `onUpdated(updated)` | passes the PATCH response to `onUpdated` | `fetchQuery` for transaction, user, contacts; `updateTransaction` |
| `ShareStatementSheet` | `open`, `onClose`, `contactId`, `contactName` | — | own `useQuery` for the statement |
| `ContactBalanceList` | `contacts`, `filter`, `onFilterChange` | `onFilterChange` | none (pure) |

The modals are rendered conditionally (`{showCreateTransaction && <CreateTransactionModal … />}`), so each open starts with fresh state and unmounting discards any half-typed form.

## Check yourself
1. Why is `Field`'s `children` a function?
2. Why does the profile page, not `ContactBalanceList`, own the filter state?
3. What problem does `useRetained` solve?
4. How can `toast()` be called from a non-component function?

## Related chapters
- [07_FORMS_AND_VALIDATION.md](07_FORMS_AND_VALIDATION.md)
- [09_FRONTEND_FUNCTION_REFERENCE.md](09_FRONTEND_FUNCTION_REFERENCE.md)
