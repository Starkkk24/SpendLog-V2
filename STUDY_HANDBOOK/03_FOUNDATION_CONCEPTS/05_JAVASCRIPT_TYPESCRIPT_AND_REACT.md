# 05 — JavaScript, TypeScript and React

> **Module:** 03 Foundation Concepts · **Read time:** 45 minutes · **Source files:** `frontend/**/*.ts(x)`

The frontend is about 13,000 lines of TypeScript and React. This chapter covers every language and React feature you need to read it, with SpendLog examples.

---

## Part A — JavaScript features used everywhere

| Feature | SpendLog example | Meaning |
|---|---|---|
| `const` / `let` | `const api = axios.create(...)`, `let refreshPromise = null` | `const` cannot be reassigned; `let` can |
| Arrow functions | `(contact) => contact.balance > 0` | Short function syntax |
| Template literals | `` `/contacts/${contactId}/balance/?settled=${settled}` `` | Strings with `${}` interpolation |
| Destructuring | `const { data, isPending, isError } = useQuery(...)` | Pull named properties out of an object |
| Destructuring with rename and default | `const { data: contacts = [], isPending: loading } = useQuery(...)` | Rename `data` to `contacts`, default to `[]` |
| Spread | `{ ...response, balance: Number(response.balance) }` | Copy an object and override some fields |
| Optional chaining | `error.response?.status`, `navigator.canShare?.({ files })` | Stop with `undefined` instead of crashing if something is missing |
| Nullish coalescing | `balanceData?.lend ?? 0` | Use the right side only if the left is `null`/`undefined` |
| `async` / `await` | `const response = await api.get("/contacts/")` | Wait for a Promise without nested callbacks |
| `try` / `catch` / `finally` | `logout()` in `services/auth.ts` | Handle errors; `finally` always runs |
| Promises | `Promise.all([invalidate(...), invalidate(...)])` | Run several async tasks and wait for all |
| Array methods | `.map`, `.filter`, `.reduce`, `.some`, `.find`, `.sort`, `.findIndex` | Transform lists without loops |
| Modules | `export default function`, `export async function`, `import x from "@/lib/api"` | Share code between files; `@/` is an alias for the `frontend/` root (set in `tsconfig.json`) |

### Promises and `async`/`await` in SpendLog

```ts
// frontend/services/contacts.ts
export async function getContacts() {
    const response = await api.get("/contacts/");   // pauses here until the HTTP response arrives
    return response.data;                           // the returned value becomes the Promise's result
}
```

An `async` function always returns a Promise. Calling `getContacts()` returns immediately; `await getContacts()` waits for it. If the request fails, the Promise *rejects* and `await` throws, which a `try/catch` can catch.

## Part B — TypeScript

TypeScript is JavaScript plus *types* that are checked before the code runs (`tsc --noEmit` passes for SpendLog). Types disappear at runtime.

| Feature | SpendLog example |
|---|---|
| Type annotation | `async function getBalance(contactId: number, settled: boolean)` |
| Object type | `type Split = { id: number; user: number \| null; amount: string; … }` |
| `interface` | `interface Contact { id: number; name: string; owner: number; created_at: string; }` |
| Union types | `"lend" \| "borrow"`, `number \| null` |
| String literal unions as enums | `type StatementStatus = "unsettled" \| "settled" \| "all"` |
| Generics | `useState<number \| null>(null)`, `useQuery<Transaction[]>(...)`, `Segmented<T extends string>` |
| `Record<K, V>` | `const variants: Record<Variant, string> = {...}` in `Button.tsx` |
| Utility types | `Omit<React.InputHTMLAttributes<HTMLInputElement>, "type">` in `PasswordInput` |
| `as const` | `[["unsettled", "Unsettled"], ["settled", "Settled"]] as const` — keeps exact literal types |
| Non-null assertion `!` | `settleTransaction.individual_transaction_id!` — "trust me, this is not undefined" |
| `any` | `catch (error: any)` — switches type checking off (ESLint reports these as errors) |

> **Watch out:** a type annotation on API data is a *promise you make*, not a check. `useQuery<Transaction[]>` tells TypeScript what you expect; nothing verifies the server actually sent it. See finding F13 and the number-format note in [07_DATA_FLOW_ARCHITECTURE.md](../02_SYSTEM_ARCHITECTURE/07_DATA_FLOW_ARCHITECTURE.md).

## Part C — React

### C.1 Components and JSX

A component is a function that returns JSX — HTML-like syntax compiled into JavaScript.

```tsx
// frontend/components/ui/EmptyState.tsx
export default function EmptyState({ icon: Icon, title, description, action }: EmptyStateProps) {
    return (
        <div className="flex animate-rise-in flex-col items-center px-6 py-14 text-center">
            <div className="mb-4 grid size-14 place-items-center rounded-full bg-sp-card text-sp-muted">
                <Icon size={26} />
            </div>
            <p className="font-semibold text-sp-text">{title}</p>
            {description && <p className="mt-1 max-w-xs text-sm text-sp-muted">{description}</p>}
            {action && <div className="mt-5">{action}</div>}
        </div>
    );
}
```

| JSX rule | Example above |
|---|---|
| `className` instead of `class` | `className="flex …"` |
| `{expression}` inserts a value | `{title}` |
| `{cond && <X/>}` renders `X` only if `cond` is truthy | `{description && <p>…</p>}` |
| Components start with a capital letter | `<Icon />` — the `icon` prop is renamed to `Icon` so JSX treats it as a component |

### C.2 Props

Props are the component's inputs, passed like HTML attributes:

```tsx
<EmptyState icon={Users} title="No contacts yet." description="Add the people you split bills with." />
```

They flow **one way**: parent → child. A child that needs to tell the parent something receives a function prop, e.g. `onClose`, `onCreated`, `onFilterChange`.

### C.3 State with `useState`

```tsx
// frontend/app/(auth)/login/page.tsx
const [username, setUsername] = useState("");
...
<Input value={username} onChange={(e) => setUsername(e.target.value)} />
```

- `useState("")` returns the current value and a setter.
- Calling the setter schedules a re-render with the new value.
- `value` + `onChange` makes a **controlled input**: React state is the single source of truth for what is typed.

### C.4 Effects with `useEffect`

Runs code *after* rendering, for things outside React (timers, event listeners, `localStorage`):

```tsx
// frontend/app/page.tsx
useEffect(() => {
    const access = localStorage.getItem("access");
    if (access) {
        router.replace("/transactions");
    }
}, [router]);
```

The array `[router]` is the *dependency list*: re-run only when these values change. A cleanup function returned from the effect runs before the next run or on unmount — see `useScrolled` removing its scroll listener.

> **Watch out:** ESLint's `react-hooks/set-state-in-effect` rule reports four places where an effect immediately calls `setState` (e.g. setting the initial participant once the user loads). It works, but causes an extra render; React recommends deriving the value during render instead.

### C.5 Other hooks in SpendLog

| Hook | Used for | Example |
|---|---|---|
| `useRef` | A mutable box that survives renders without causing re-renders; or a DOM element reference | `pendingRef` to scroll the pending list into view on the profile page |
| `useMemo` | Cache a computed value | `AmountKeypad` caches `calculateExpression(value)` |
| `useId` | Unique id for label/input pairs | `Field` in `Input.tsx` |
| `useSyncExternalStore` | Subscribe to a store that lives outside React | `Toaster` reads the module-level toast list |
| `forwardRef` | Let a parent get the inner `<button>`/`<input>` DOM node | `Button`, `Input` |
| `createPortal` | Render into `document.body` so overlays escape parent styles | `Sheet`, `Dialog` |
| Custom hooks | Your own `use…` functions combining others | `usePresence`, `useScrollLock`, `useRetained`, `useScrolled` |
| Library hooks | `useRouter`, `useParams`, `usePathname` (Next.js); `useQuery`, `useQueryClient`, `useIsFetching` (TanStack) | pages |

### C.6 Rendering lists

```tsx
{displayedContacts.map((contact, index) => (
    <div key={contact.id} …>…</div>
))}
```

`key` tells React which item is which between renders; use a stable id, not the index.

### C.7 Event handlers

```tsx
<form onSubmit={handleSubmit}>   // React passes an event object
async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();      // stop the browser's full-page form submission
    ...
}
```

## Check yourself
1. What does `const { data: contacts = [] } = useQuery(...)` do, piece by piece?
2. Why does the login input need both `value` and `onChange`?
3. What is the dependency array of `useEffect` for?
4. Why does `Sheet` render through `createPortal`?
5. What does `useQuery<Contact[]>` guarantee at runtime?

## Related chapters
- [06_NEXTJS_FUNDAMENTALS.md](06_NEXTJS_FUNDAMENTALS.md)
- [06_FRONTEND/03_COMPONENTS_STATE_PROPS_AND_HOOKS.md](../06_FRONTEND/03_COMPONENTS_STATE_PROPS_AND_HOOKS.md)
