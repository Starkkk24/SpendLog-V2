# 09 — Frontend Function Reference

> **Module:** 06 Frontend · A lookup table. Service functions are listed in full in [04_SERVICES_AND_API_ABSTRACTION.md](04_SERVICES_AND_API_ABSTRACTION.md); this chapter covers everything else that contains logic.

Format: **name** · location · purpose · inputs → output · notes.

---

## A. `lib/`

| Function | Location | Purpose | In → Out | Notes |
|---|---|---|---|---|
| `api` (default export) | [lib/api.ts](../../frontend/lib/api.ts) | Axios instance with `baseURL` and both interceptors | — | The only HTTP client used by services |
| request interceptor | lib/api.ts:11 | Add `Authorization: Bearer` | config → config | Browser-only guard |
| response interceptor | lib/api.ts:23 | Refresh on 401, replay, end session on 4xx refresh | error → response \| rejection | Shared `refreshPromise` |
| `cn(...classes)` | [lib/cn.ts](../../frontend/lib/cn.ts) | Join class names, dropping `false`/`null`/`undefined` | strings → string | `cn("a", cond && "b")` |
| `toApiDateTime(local)` | [lib/datetime.ts](../../frontend/lib/datetime.ts) | Local `YYYY-MM-DDTHH:mm` → ISO UTC | string → string | Returns the input unchanged if it cannot be parsed |
| `statementLines(input)` | [lib/statement.ts:79](../../frontend/lib/statement.ts#L79) | Rows → printable lines, **oldest first** | `StatementInput` → `StatementLine[]` | `byMe` = you paid/lent; `remaining` only for partly settled rows; ✓ ticks only in "all" |
| `statementHeading(input)` | lib/statement.ts:95 | Title + subtitle | → `{title, subtitle}` | e.g. "Expenses with alice", "1 Oct – 7 Nov 2026 · Unsettled" |
| `statementTotal(input)` | lib/statement.ts:102 | Bottom line | → `{label, value, tone}` | "You owe me ₹…", "I owe you ₹…", "All settled up", or "Total settled" |
| `buildStatementMessage(input)` | lib/statement.ts:128 | WhatsApp text: bold title, then a padded table inside a triple-backtick (monospace) block | → string | Column widths computed from the longest cell |
| `statementBounds(from, to)` | lib/statement.ts:160 | Local dates → API bounds | → `{from?, to?}` ISO | `to` becomes the start of the **next** day (exclusive bound) |
| `renderStatementImage(input)` | [lib/statementImage.ts:34](../../frontend/lib/statementImage.ts#L34) | Draw the statement on a canvas | → `Promise<Blob>` (PNG) | Reads theme colours and the page font; draws at up to 2× but caps total pixels (iOS limit ~16.7M) |
| `fit(ctx, value, maxWidth)` | lib/statementImage.ts:26 | Truncate text with "…" to fit | → string | |

## B. `hooks/`

| Hook | Location | Returns | Used by |
|---|---|---|---|
| `usePresence(open, exitMs=220)` | [hooks/useOverlay.ts:9](../../frontend/hooks/useOverlay.ts#L9) | `{mounted, closing}` | `Sheet` (220 ms), `Dialog` (150 ms) |
| `useScrollLock(active)` | useOverlay.ts:30 | — | `Sheet`, `Dialog` |
| `useEscape(active, onEscape)` | useOverlay.ts:45 | — | `Sheet`, `Dialog` |
| `useRetained(value)` | useOverlay.ts:61 | last non-null value | settle sheets on detail and contact pages |
| `useScrolled(threshold=4)` | [hooks/useScrolled.ts:6](../../frontend/hooks/useScrolled.ts#L6) | boolean | `PageHeader` |
| `useScrollingDown(tolerance=8)` | useScrolled.ts:20 | boolean | `FAB` |

## C. Pages — handlers and derived values

### `app/page.tsx` — `Home`
| Logic | Purpose |
|---|---|
| `useEffect` → `router.replace("/transactions")` if `localStorage.access` | Skip landing when logged in |

### `app/(auth)/login/page.tsx` — `LoginPage`
| Function | Purpose |
|---|---|
| `handleSubmit(event)` | Trim username, `login()`, navigate; toast on error |

### `app/(auth)/signup/page.tsx` — `SignupPage`
| Function | Purpose |
|---|---|
| `handleSubmit(event)` | `signup()`, toast + go to `/login`; map field errors |

### `app/(main)/contacts/page.tsx` — `ContactsPage`
| Function / value | Purpose |
|---|---|
| `useQuery(["contacts"])` | List |
| `handleCreate(event)` | Create, invalidate, clear input |
| `handleUpdate(id)` | Rename, invalidate, exit edit mode |
| `handleDelete(id)` | Delete, invalidate; show backend `error` in a dialog |
| `displayedContacts` | Filter by `searchQuery` (case-insensitive), sort A→Z / Z→A with `localeCompare` |

### `app/(main)/contacts/[id]/page.tsx` — `ContactProfilePage`
| Function / value | Purpose |
|---|---|
| `invalidateFinancialData()` | Invalidate `["contactBalance", id]`, `["profileBalance"]`, `["transactions"]`, `["transaction"]` |
| `useQuery(["contactBalance", id, showSettled])` | Balance + rows (numbers normalised) |
| `openSettleModal(row)` / `closeSettleModal()` | Settle sheet |
| `handleSettleAmount()` / `handleSettleCompletely()` | Route to split or individual settle service by `row.type` |
| `handleUnsettle(row)` | Same routing for unsettle |
| `handleDeleteIndividualTransaction()` | Delete (only offered when unsettled) |
| `handleSettleAll()` | `settleContactBalance(id)` |
| `handleCreateIndividualTransaction()` | Validate amount > 0 and date-time, then create |
| `filteredTransactions` | Search note, payer, "you lent"/"you borrowed", and amounts (ignoring ₹ and commas) |
| `sortedTransactions`, `groups` | Sort (newest/oldest/high/low) and group consecutive rows by day label |

### `app/(main)/transactions/page.tsx` — `TransactionsPage`
| Function / value | Purpose |
|---|---|
| `useQuery(["transactions"])` | List |
| `filteredTransactions` | Search note, total (ignoring ₹/commas/spaces), payer and participant names; your own entries match **"you"** |
| `sortedTransactions` | Newest/oldest by date; high/low by `Number(total_amount)` |
| `groups` | Day sections (`toLocaleDateString("en-IN", {day: "2-digit", month: "short"})`) |
| `onCreated` (passed to the modal) | Background invalidation of list + balances |

### `app/(main)/transactions/[id]/page.tsx` — `TransactionDetailPage`
| Function / value | Purpose |
|---|---|
| `invalidateFinancialData()` | `["transactions"]`, `["profileBalance"]`, `["contactBalance"]` |
| `invalidateTransactionAndFinancialData()` | the above + `["transaction", id]` |
| `canSettle(split)` | UI mirror of the backend rule: you paid and it is a contact's split, or a contact paid and it is your split |
| `handleSettleAmount()` / `handleSettleCompletely()` / `handleUnsettle(id)` | Settlement services + invalidation |
| `handleDelete()` → `confirmDelete(id)` | Confirm via `toast.action`, delete, invalidate, navigate |
| `settledTotal`, `remainingTotal`, `settledPercent` | Progress bar |
| `onUpdated` (passed to the edit modal) | `setQueryData` + invalidate |

### `app/(main)/profile/page.tsx` — `ProfilePage`
| Function / value | Purpose |
|---|---|
| `useQuery(["currentUser"])`, `useQuery(["profileBalance"])` | Username, balances |
| `showPending(filter)` | Set the list filter and scroll the pending section into view |
| `handleLogout()` | `logout()`, `queryClient.clear()`, go to `/login` — also offered in the error state |

## D. Feature components

### `CreateTransactionModal` ([file](../../frontend/components/transactions/CreateTransactionModal.tsx))
| Function | Line | Purpose |
|---|---|---|
| `getCurrentDate()`, `getCurrentTime()`, `formatDate()`, `formatMoney()` | 109–180 | Defaults and display |
| `evaluateExpression(expr)` | 187 | Safe arithmetic parser |
| `splitIntoEqualAmounts(total, count)` | 405 | Equal split in whole paise |
| `loadData()` (effect) | 565 | `fetchQuery` current user + contacts |
| `toggleContact`, `toggleUser`, `isParticipant` | 724–870 | Participant selection |
| `updateParticipantAmount(type, id, value)` | 874 | Amount mode with auto-rebalancing of non-manual participants |
| `updateParticipantPercentage(type, id, value)` | 1009 | Percentage mode, same idea in basis points |
| `applyEqualSplit()` | 1163 | Equal split + reset manual flags |
| `handleCreateContact()` | 1262 | Inline contact creation; adds them as a participant |
| `handleCreateTransaction()` | 1338 | Client checks, payload, POST, `onCreated`, `onClose` |
| Unused | — | `openSplitSheet` and six `cmdk` imports (ESLint warnings) |

### `EditTransactionModal` ([file](../../frontend/components/transactions/EditTransactionModel.tsx))
| Function | Line | Purpose |
|---|---|---|
| `keyOf(person)` | 95 | `"user:1"` / `"contact:4"` |
| `dateTimeParts(value)` | 103 | ISO → local date and time strings for the inputs |
| `apiError(data)` | 137 | Flatten any DRF error into text |
| `isLockedSplit(split, payerKey)` | 163 | Settled and not the original payer |
| `splitIntoEqualAmounts`, `allocateByWeights`, `percentagesFromAmounts`, `amountsFromPercentages`, `distributeEqually` | 173–330 | Money arithmetic that keeps locked splits fixed |
| `load()` (effect) | 396 | `fetchQuery` transaction, user, contacts; build the form |
| `hasRealSettlement` | 476 | Locks total and payer |
| `addParticipant`, `removeParticipant`, `changePayer`, `addSelectedParticipant` | 659–822 | Participant edits; `changePayer` resets the old payer's auto-settlement and adds the new payer |
| `handleCreateContact()` | 823 | Inline contact creation |
| `selectEqualMode`, `selectAmountMode`, `selectPercentageMode`, `updateSplitAmount`, `updateSplitPercentage` | 874–1100 | Split modes |
| `handleSave()` | 1112 | Validate, convert percentages, PATCH, `onUpdated`, close |

### `ShareStatementSheet` ([file](../../frontend/components/contacts/ShareStatementSheet.tsx))
| Function | Line | Purpose |
|---|---|---|
| `copyText(text)` | 23 | Clipboard API on HTTPS; hidden-textarea `execCommand("copy")` fallback on plain HTTP (LAN testing) |
| `useQuery([...statement key])` | 56 | Statement with `keepPreviousData` |
| image effect | 94 | Pre-render the PNG whenever data changes (sharing must happen directly in the tap handler) |
| `handleShareImage()` | 120 | `navigator.share({files})` where supported, otherwise download |
| `handleCopy()` | 145 | Copy the WhatsApp text |
| `handleWhatsApp()` | 154 | Open `https://wa.me/?text=…` |

## E. UI component logic worth knowing

| Component | Logic |
|---|---|
| `Avatar` | `initials(name)` (first letters of the first two words); tone = sum of char codes mod 5 |
| `Toast` | `show`, `dismiss` (marks `leaving`, removes after 180 ms), max 3 toasts |
| `AmountKeypad` | `tokenize`, `calculateExpression` (exported), `formatResult`, `appendNumber` (one decimal point per number), `appendOperator`, `handleBackspace`, `handleConfirm` |
| `BottomNav` | `activeIndex` from `pathname.startsWith(href)`; sliding pill via CSS transform |
| `FetchProgress` | Visible 250 ms after `useIsFetching() > 0` |
