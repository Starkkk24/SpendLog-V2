# PROJECT_INVENTORY — Verified Implementation Inventory

> **Control file 1 of 2.** This is the fact base for the whole handbook. Every other chapter is written from what is recorded here. If a chapter and this file disagree, this file wins — and then the chapter needs fixing.
>
> **Control file 2 of 2** is [LEARNING_PROGRESS.md](LEARNING_PROGRESS.md), which tracks *your* understanding rather than the code.

| Item | Value |
|---|---|
| Audited commit | `8e648b9` — "feat: list pending settlements by contact on profile page" (2026-11-02) |
| Audit date | 2026-11-07 |
| Last handbook update | 2026-12-01, checked against `646b8bd` — "fix: block split/total mismatches on edit and reject bad amounts" (fixes F1, F3, F4, F18, F20) |
| Branch | `main` (only branch; remote `origin` → `github.com/Starkkk24/SpendLog-V2`) |
| Total commits | 61, single author |
| Method | Every backend file read in full; every frontend service, library, hook, page and layout read; the two large modal components read at function level; git history and key diffs inspected; backend tests run; behaviour probes run against a throwaway in-memory SQLite database |

---

## How to read the verification labels

Each fact in this inventory carries one of these labels:

| Label | Meaning |
|---|---|
| **Verified (code)** | Read directly in the source file linked next to it. |
| **Verified (run)** | Observed by actually running code (the test suite or a probe script) during the audit. |
| **Verified (git)** | Established from commit history or diffs. |
| **Inferred** | A reasonable conclusion from the code, but not directly proven. The reasoning is given. |
| **Not verifiable from repo** | Lives outside the repository (for example in the Vercel or Render dashboard). Documented as "what you should check", never as fact. |

---

## 1. Verified technologies

| Layer | Technology | Version | Where it is declared | Status |
|---|---|---|---|---|
| Backend language | Python | 3.14.8 (local virtualenv) | `backend/venv` | Verified (run) |
| Web framework | Django | 6.0.4 | [requirements.txt](../../backend/requirements.txt) | Verified (code) |
| API framework | Django REST Framework (DRF) | 3.17.1 | requirements.txt | Verified (code) |
| Tokens | djangorestframework-simplejwt + PyJWT | 5.5.1 / 2.12.1 | requirements.txt | Verified (code) |
| Token blacklist | `rest_framework_simplejwt.token_blacklist` app | (part of SimpleJWT) | [settings.py:64](../../backend/backend/settings.py#L64) | Verified (code) |
| CORS | django-cors-headers | 4.9.0 | requirements.txt | Verified (code) |
| Production web server | Gunicorn | 26.2.0 | requirements.txt | Verified (code) — start command itself is not in the repo |
| Static files in production | WhiteNoise | 6.12.0 | requirements.txt, [settings.py:77](../../backend/backend/settings.py#L77) | Verified (code) |
| PostgreSQL driver | psycopg2-binary | 2.9.12 | requirements.txt | Verified (code) |
| Env loading | python-dotenv | 1.2.2 | requirements.txt | Verified (code) |
| Local database | SQLite (`backend/db.sqlite3`) | — | [settings.py:134-140](../../backend/backend/settings.py#L134-L140) | Verified (code) |
| Remote database | PostgreSQL hosted on Supabase, switched on by `USE_SUPABASE=True` | — | [settings.py:117-133](../../backend/backend/settings.py#L117-L133) | Verified (code) |
| Frontend framework | Next.js (App Router) | 16.2.4 | [package.json](../../frontend/package.json) | Verified (code) |
| UI library | React / React DOM | 19.2.4 | package.json | Verified (code) |
| Language | TypeScript (strict mode) | ^5 | package.json, [tsconfig.json](../../frontend/tsconfig.json) | Verified (code) |
| Styling | Tailwind CSS v4 via `@tailwindcss/postcss` | ^4.3.3 | package.json, [globals.css](../../frontend/app/globals.css) | Verified (code) |
| HTTP client | Axios | ^1.18.1 | package.json, [lib/api.ts](../../frontend/lib/api.ts) | Verified (code) |
| Server-state cache | TanStack Query (+ Devtools) | ^5.105.0 | package.json, [providers.tsx](../../frontend/app/providers.tsx) | Verified (code) |
| PWA / service worker | Serwist (`@serwist/next`, `serwist`) | ^9.5.13 | package.json, [next.config.ts](../../frontend/next.config.ts), [sw.ts](../../frontend/app/sw.ts) | Verified (code) |
| Icons | lucide-react | ^1.49.0 | package.json | Verified (code) |
| Command palette | cmdk | ^1.1.1 | imported in `CreateTransactionModal.tsx`, but **none of its components are used** in the JSX (dead import) | Verified (code) |
| Bundler | **Webpack** (forced with `--webpack`; Turbopack is Next 16's default) | — | package.json scripts | Verified (code) |
| Frontend hosting | Vercel (`https://spendlog-v2.vercel.app`) | — | appears in `CORS_ALLOWED_ORIGINS` | Verified (code) for the URL; dashboard settings are Not verifiable from repo |
| Backend hosting | Render (reads `RENDER_EXTERNAL_HOSTNAME`) | — | [settings.py:41-44](../../backend/backend/settings.py#L41-L44) | Verified (code) for the env var; service settings are Not verifiable from repo |

**Not present** (searched for and not found): Supabase Auth or the Supabase JS client (authentication is 100% Django + SimpleJWT), Redux/Zustand, React Hook Form/Zod, a frontend test framework, `proxy.ts`/`middleware.ts`, `vercel.json`, `render.yaml`, `Procfile`, Dockerfile, CI workflows, DRF ViewSets/routers, Django signals, custom middleware, custom permission classes, custom model managers, a Postman collection.

---

## 2. Actual repository structure

Generated files, dependencies, caches and secrets are excluded. The full annotated tree is in [02_COMPLETE_REPOSITORY_FILE_TREE.md](../02_SYSTEM_ARCHITECTURE/02_COMPLETE_REPOSITORY_FILE_TREE.md).

```text
SpendLog-V2/
├── README.md                     # Project README (partly outdated — see §14)
├── CODEBASE_STATE.md             # Snapshot from 2026-08-15 (outdated — see §14)
├── # File Tree: SpendLog-V2.md   # Tree from 2026-08-17 (outdated)
├── .gitignore  .codex (empty)  .env (untracked)
├── backend/
│   ├── manage.py  requirements.txt  db.sqlite3 (untracked)  .env (untracked)
│   ├── backend/      # Django *project* package: settings.py, urls.py, wsgi.py, asgi.py
│   └── accounts/     # The only Django *app*: models, serializers, views, admin, tests, migrations/0001–0007
└── frontend/
    ├── app/          # Next.js App Router: layout.tsx, providers.tsx, manifest.ts, sw.ts, page.tsx,
    │                 #   offline/, (auth)/login, (auth)/signup, (main)/{contacts,transactions,profile,dashboard}
    ├── components/   # auth/, contacts/, navigation/, profile/, transactions/, ui/ (16 primitives)
    ├── hooks/        # useOverlay.ts, useScrolled.ts
    ├── lib/          # api.ts (Axios), cn.ts, datetime.ts, statement.ts, statementImage.ts
    ├── services/     # auth.ts, balance.ts, contacts.ts, transactions.ts
    ├── public/       # icons/, sw.js (generated by Serwist but committed), default SVGs
    └── next.config.ts  package.json  tsconfig.json  eslint.config.mjs  postcss.config.mjs  AGENTS.md  CLAUDE.md
```

Size (lines, verified with `wc -l`): backend Python ≈ 3,070 lines, of which `views.py` 975, `tests.py` 855, `serializers.py` 570 (as of `646b8bd`). Frontend TS/TSX ≈ 13,100 lines, of which `CreateTransactionModal.tsx` 2,356, `transactions/[id]/edit/page.tsx` 2,100, `EditTransactionModel.tsx` 1,926.

---

## 3. Backend application inventory

| Component | File | Contents | Status |
|---|---|---|---|
| Project package | `backend/backend/` | `settings.py`, `urls.py` (all routes, flat), `wsgi.py`, `asgi.py` | Verified (code) |
| App `accounts` | `backend/accounts/` | Owns *both* authentication endpoints and all domain data | Verified (code) |
| Models | [models.py](../../backend/accounts/models.py) | `Contact`, `Transaction`, `TransactionSplit`, `IndividualTransaction` (+ Django's built-in `User`) | Verified (code) |
| Serializers | [serializers.py](../../backend/accounts/serializers.py) | `SignupSerializer`, `ContactSerializer`, `TransactionSplitSerializer`, `TransactionSerializer` (custom `validate`/`create`/`update`), `IndividualTransactionSerializer` | Verified (code) |
| Views | [views.py](../../backend/accounts/views.py) | 3 class-based `APIView`s (`LoginAPI`, `SignupAPI`, `LogoutAPI`), 15 function-based views with `@api_view`, 5 plain helper functions (`get_user_transactions`, `contact_splits`, `contact_ledger`, `ledger_balance`, `parse_amount`; the last was added in `646b8bd`) | Verified (code) |
| Third-party view | SimpleJWT `TokenRefreshView` | Mounted at `/refresh/` | Verified (code) |
| Admin | [admin.py](../../backend/accounts/admin.py) | All 4 models registered with `list_display` | Verified (code) |
| Middleware | settings.py | Only Django/third-party middleware (CORS, Security, WhiteNoise, Session, Common, CSRF, Auth, Messages, Clickjacking). No custom middleware. | Verified (code) |
| Authentication class | settings.py `REST_FRAMEWORK` | `JWTAuthentication` is the *only* default authentication class | Verified (code) |
| Permissions | per view | `@permission_classes([IsAuthenticated])` on every domain view; **no global default permission**, so the three auth `APIView`s fall back to DRF's default `AllowAny` | Verified (code) |
| Signals, managers, custom validators classes | — | None | Verified (code) |
| Tests | [tests.py](../../backend/accounts/tests.py) | 42 tests in 6 classes; all pass | Verified (run) |

---

## 4. API endpoint inventory

All paths are relative to the backend base URL. All routes live in [backend/backend/urls.py](../../backend/backend/urls.py). "JWT" means a valid `Authorization: Bearer <access>` header is required; without it the response is **401**. Full request/response examples are in [14_APPENDICES/01_API_ENDPOINT_REFERENCE.md](../14_APPENDICES/01_API_ENDPOINT_REFERENCE.md).

| # | Path | Methods | View | Auth | Serializer | Models touched | Purpose |
|---|---|---|---|---|---|---|---|
| 1 | `admin/` | — | Django admin site | Django session (staff) | — | all | Admin UI |
| 2 | `login/` | POST | `LoginAPI` (APIView) | none (AllowAny) | — (manual) | User | Check credentials with `authenticate()`; return `{access, refresh}` or 401 |
| 3 | `signup/` | POST | `SignupAPI` (APIView) | none | `SignupSerializer` | User | Create a user; 201 or 400 with field errors |
| 4 | `protected/` | GET | `protected_view` | JWT | — | User | Return `{message, id, user}` — used by the frontend as "who am I" |
| 5 | `refresh/` | POST | SimpleJWT `TokenRefreshView` | none | SimpleJWT's | token blacklist tables | Exchange a refresh token for a new access token |
| 6 | `logout/` | POST | `LogoutAPI` (APIView) | none (token in body) | — | token blacklist tables | Blacklist the refresh token |
| 7 | `contacts/` | GET, POST | `contact_list` | JWT | `ContactSerializer` | Contact | List own contacts / create one (`owner=request.user`) |
| 8 | `contacts/<pk>/` | GET, PATCH, DELETE | `contact_detail` | JWT | `ContactSerializer` | Contact, TransactionSplit, IndividualTransaction | Read / rename / delete; delete refused (400) if the contact appears in any split or has any lend/borrow entry |
| 9 | `transactions/` | GET, POST | `transaction_list` | JWT | `TransactionSerializer` | Transaction, TransactionSplit, User, Contact | List the user's transactions / create one with splits (atomic) |
| 10 | `transactions/<pk>/` | GET, PATCH, DELETE | `transaction_detail` | JWT | `TransactionSerializer` | same | Read / settlement-aware edit / delete (splits cascade) |
| 11 | `contacts/<pk>/balance/` | GET `?settled=true\|false` | `balance_view` | JWT | — (dict rows) | Contact, TransactionSplit, Transaction, IndividualTransaction | Net balance with one contact + the rows for the Unsettled or Settled tab |
| 12 | `contacts/<pk>/settle-all/` | POST | `settle_contact_view` | JWT | — | TransactionSplit, IndividualTransaction | Mark every open item with a contact as fully settled (atomic, bulk `UPDATE`) |
| 13 | `contacts/<pk>/statement/` | GET `?status=unsettled\|settled\|all&from=&to=` | `statement_view` | JWT | — | same as #11 | Rows for a shareable statement, with optional ISO date bounds |
| 14 | `profile/balance/` | GET | `profile_balance_view` | JWT | — | TransactionSplit, Transaction, Contact, IndividualTransaction | Overall balance, total lent/borrowed, per-contact pending list |
| 15 | `transaction-splits/<split_id>/settle/` | POST `{amount}` or `{complete: true}` | `settle_split_view` | JWT + manual ownership check (403) | — | TransactionSplit | Partial or full settlement of one split |
| 16 | `transaction-splits/<split_id>/unsettle/` | POST | `unsettle_split_view` | JWT + manual check (403) | — | TransactionSplit | Reset `settled_amount` to 0 |
| 17 | `contacts/<contact_id>/individual-transactions/` | GET, POST | `individual_transaction_list` | JWT | `IndividualTransactionSerializer` | IndividualTransaction, Contact | List / create lend-borrow entries with one contact |
| 18 | `individual-transactions/<id>/settle/` | POST `{amount}` or `{complete: true}` | `settle_individual_transaction_view` | JWT | — | IndividualTransaction | Partial/full settlement |
| 19 | `individual-transactions/<id>/unsettle/` | POST | `unsettle_individual_transaction_view` | JWT | — | IndividualTransaction | Reset to unsettled |
| 20 | `individual-transactions/<id>/` | DELETE | `delete_individual_transaction_view` | JWT | — | IndividualTransaction | Delete; refused (400) once any amount is settled |

Response conventions (Verified (code)): success bodies are serializer output or hand-built dicts; errors are either DRF serializer error dicts (`{"field": ["message"]}`) or `{"error": "message"}`. Ownership failures return **404** for contacts/transactions/individual transactions (existence is not leaked — Verified (run) by `test_other_users_contact_returns_404_without_data`) and **403** for splits.

---

## 5. Frontend inventory

### 5.1 Routes (App Router)

| URL | File | Reached from the UI? | Notes |
|---|---|---|---|
| `/` | [app/page.tsx](../../frontend/app/page.tsx) | entry | Redirects to `/transactions` if an access token is in `localStorage` |
| `/login` | [app/(auth)/login/page.tsx](../../frontend/app/%28auth%29/login/page.tsx) | yes | Trims username, calls `login()` |
| `/signup` | [app/(auth)/signup/page.tsx](../../frontend/app/%28auth%29/signup/page.tsx) | yes | Shows field errors from the 400 response |
| `/contacts` | [app/(main)/contacts/page.tsx](../../frontend/app/%28main%29/contacts/page.tsx) | bottom nav | List, search, sort, create, rename, delete |
| `/contacts/[id]` | [app/(main)/contacts/[id]/page.tsx](../../frontend/app/%28main%29/contacts/[id]/page.tsx) | yes | Balance, ledger tabs, settle, lend/borrow, settle-all, share statement |
| `/transactions` | [app/(main)/transactions/page.tsx](../../frontend/app/%28main%29/transactions/page.tsx) | bottom nav | List grouped by day, search, sort, create modal |
| `/transactions/[id]` | [app/(main)/transactions/[id]/page.tsx](../../frontend/app/%28main%29/transactions/[id]/page.tsx) | yes | Detail, settle/unsettle splits, edit modal, delete |
| `/profile` | [app/(main)/profile/page.tsx](../../frontend/app/%28main%29/profile/page.tsx) | bottom nav | Overall balance, lent/borrowed, pending settlements, logout |
| `/offline` | [app/offline/page.tsx](../../frontend/app/offline/page.tsx) | service-worker fallback | Static page precached by Serwist |
| `/dashboard` | [app/(main)/dashboard/page.tsx](../../frontend/app/%28main%29/dashboard/page.tsx) | **no** | Legacy page from May 2026 (logout + two buttons) |
| `/transactions/new` | [app/(main)/transactions/new/page.tsx](../../frontend/app/%28main%29/transactions/new/page.tsx) | **no** | Legacy full-page form, replaced by `CreateTransactionModal` on 2026-10-03 |
| `/transactions/[id]/edit` | [app/(main)/transactions/[id]/edit/page.tsx](../../frontend/app/%28main%29/transactions/[id]/edit/page.tsx) | **no** | Legacy full-page editor, replaced by `EditTransactionModal` on 2026-10-13 |

All pages are **client components** (`"use client"`), except the root layout, the `(main)` layout, the offline page and `AuthShell` (Verified (code)). There is no `proxy.ts` (Next 16's new name for middleware), so **no server-side route guard exists**.

### 5.2 Services → backend endpoints

| Service function | File | HTTP | Endpoint | Used by |
|---|---|---|---|---|
| `login(username, password)` | [services/auth.ts](../../frontend/services/auth.ts) | POST | `/login/` | login page — also writes both tokens to `localStorage` |
| `logout()` | auth.ts | POST | `/logout/` | profile page, dashboard — always clears tokens in `finally` |
| `getProtectedData()` | auth.ts | GET | `/protected/` | dashboard |
| `getCurrentUser()` | auth.ts | GET | `/protected/` | profile, create/edit modals, legacy pages |
| `signup(u, p, p2)` | auth.ts | POST | `/signup/` | signup page |
| `getContacts()` / `getContact(id)` | [services/contacts.ts](../../frontend/services/contacts.ts) | GET | `/contacts/`, `/contacts/:id/` | contacts page, modals (`getContact` is currently unused) |
| `createContact` / `updateContact` / `deleteContact` | contacts.ts | POST / PATCH / DELETE | `/contacts/`, `/contacts/:id/` | contacts page, modals |
| `getBalance(id, settled)` | [services/balance.ts](../../frontend/services/balance.ts) | GET | `/contacts/:id/balance/?settled=` | contact page |
| `settleContactBalance(id)` | balance.ts | POST | `/contacts/:id/settle-all/` | contact page |
| `getProfileBalance()` | balance.ts | GET | `/profile/balance/` | profile page |
| `getStatement(id, params)` | balance.ts | GET | `/contacts/:id/statement/` | `ShareStatementSheet` |
| `getTransactions` / `getTransaction` | [services/transactions.ts](../../frontend/services/transactions.ts) | GET | `/transactions/`, `/transactions/:id/` | list, detail, edit modal |
| `createTransaction` / `updateTransaction` / `deleteTransaction` | transactions.ts | POST / PATCH / DELETE | `/transactions/`, `/transactions/:id/` | create modal, edit modal, detail page |
| `settleSplit` / `settleSplitCompletely` / `unsettleSplit` | transactions.ts | POST | `/transaction-splits/:id/settle/` and `/unsettle/` | detail page, contact page |
| `createIndividualTransaction` | transactions.ts | POST | `/contacts/:id/individual-transactions/` | contact page |
| `settleIndividualTransaction(Completely)` / `unsettleIndividualTransaction` / `deleteIndividualTransaction` | transactions.ts | POST / POST / DELETE | `/individual-transactions/:id/...` | contact page |

Every service imports the single Axios instance from [lib/api.ts](../../frontend/lib/api.ts) (Verified (code)). The GET list endpoint for individual transactions (`GET /contacts/:id/individual-transactions/`) has **no frontend caller**; the contact page gets those rows from `/balance/` instead.

### 5.3 Components, hooks, libraries

| Group | Items |
|---|---|
| `components/ui` | `AmountKeypad` (calculator keypad + `calculateExpression`), `Avatar`, `Button`, `Card`, `Dialog`, `EmptyState`, `FAB`, `Input` + `Field`, `Logo`, `PasswordInput`, `Segmented`, `Sheet`, `Skeleton` (+ `ListSkeleton`, `CardSkeleton`, `DelayedSkeleton`), `Spinner`, `Toast` (+ `toast()` API, `Toaster`) |
| `components/navigation` | `BottomNav`, `FetchProgress` (uses `useIsFetching`), `PageHeader` |
| `components/transactions` | `CreateTransactionModal`, `EditTransactionModel.tsx` (exports `EditTransactionModal` — the file name has a typo, "Model") |
| `components/contacts` | `ShareStatementSheet` |
| `components/profile` | `ContactBalanceList` |
| `components/auth` | `AuthShell` |
| `hooks` | `usePresence`, `useScrollLock`, `useEscape`, `useRetained` (useOverlay.ts); `useScrolled`, `useScrollingDown` (useScrolled.ts) |
| `lib` | `api` (Axios instance), `cn` (class joiner), `toApiDateTime`, statement text builder, statement PNG renderer (Canvas 2D) |

### 5.4 TanStack Query keys (Verified (code))

| Query key | Fetcher | Defined in |
|---|---|---|
| `["contacts"]` | `getContacts` | contacts page; also `fetchQuery` in both modals |
| `["transactions"]` | `getTransactions` | transactions page |
| `["transaction", id]` | `getTransaction(id)` | detail page; `fetchQuery` in edit modal; written with `setQueryData` after edit |
| `["contactBalance", id, showSettled]` | `getBalance` | contact page |
| `["contactBalance", id, "statement", status, from, to]` | `getStatement` | `ShareStatementSheet` (deliberately nested under `contactBalance` so the same invalidation refreshes it) |
| `["profileBalance"]` | `getProfileBalance` | profile page |
| `["currentUser"]` | `getCurrentUser` | profile page, modals |
| `["protectedData"]` | `getProtectedData` | dashboard |

Global defaults: `staleTime` 2 min, `gcTime` 10 min, `refetchOnWindowFocus: true`, `retry: 1`. **`useMutation` is not used anywhere** — writes call service functions directly and then call `invalidateQueries`. On logout the whole cache is cleared with `queryClient.clear()`.

---

## 6. Database model inventory

Full field tables and the ER diagram: [07_DATABASE/02_SPENDLOG_ER_DIAGRAM.md](../07_DATABASE/02_SPENDLOG_ER_DIAGRAM.md).

| Model (table) | Key fields | Relationships | Constraints |
|---|---|---|---|
| `User` (`auth_user`, Django built-in) | `username`, hashed `password` | — | unique `username` |
| `Contact` (`accounts_contact`) | `name` (100), `created_at` | `owner` → User, PROTECT, `related_name="contacts"` | `UniqueConstraint(owner, name)` |
| `Transaction` (`accounts_transaction`) | `total_amount` Decimal(10,2), `note`, `transaction_datetime`, `created_at` | `payer_user` → User (nullable, PROTECT); `payer_contact` → Contact (nullable, PROTECT) | "exactly one payer" enforced in the serializer only, not in the database |
| `TransactionSplit` (`accounts_transactionsplit`) | `amount`, `settled_amount` (default 0) | `transaction` → Transaction, **CASCADE**, `related_name="splits"`; `user` → User (nullable, PROTECT); `contact` → Contact (nullable, PROTECT) | `UniqueConstraint(transaction, user)`, `UniqueConstraint(transaction, contact)` |
| `IndividualTransaction` (`accounts_individualtransaction`) | `direction` ∈ {lend, borrow}, `amount`, `settled_amount`, `note`, `transaction_datetime`, `created_at` | `contact` → Contact, PROTECT, `related_name="individual_transactions"` | `choices` on direction (validated by DRF) |

No custom indexes beyond those Django creates for primary keys, foreign keys and unique constraints. No `Meta.ordering`. Migrations `0001`–`0007` (history in [07_DATABASE/06_MIGRATIONS.md](../07_DATABASE/06_MIGRATIONS.md)); `0006` contains a hand-written `RunPython` data migration that converted a boolean `settled` into `settled_amount`.

Database configuration (Verified (code)): SQLite by default; PostgreSQL when `USE_SUPABASE=True`, reading `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` (default `6543`), with `sslmode=require` and `CONN_MAX_AGE=0`.

---

## 7. Authentication flow inventory

| Step | Where | Status |
|---|---|---|
| Signup creates a Django `User` via `create_user` (password hashed) | `SignupSerializer.create` | Verified (code) |
| Login uses `django.contrib.auth.authenticate()` then `RefreshToken.for_user(user)` | `LoginAPI.post` | Verified (code) |
| Token lifetimes: access **10 minutes**, refresh **7 days**; rotation not enabled | `SIMPLE_JWT` in settings.py | Verified (code) |
| Tokens stored in browser `localStorage` under keys `access` and `refresh` | `services/auth.ts` | Verified (code) |
| Every request gets `Authorization: Bearer <access>` from a request interceptor | `lib/api.ts` | Verified (code) |
| On 401: one shared refresh call (`refreshPromise`), store new access, retry once | `lib/api.ts` | Verified (code) |
| Refresh rejected with any 4xx → clear tokens, hard redirect to `/login`; network/5xx → keep tokens | `lib/api.ts` (commits `67599a7`, `cd0a08b`) | Verified (code), Verified (git) |
| Logout blacklists the refresh token; a later refresh with it returns 401 | `LogoutAPI` | Verified (run) |
| The **access** token keeps working after logout until it expires (≤ 10 min) | — | Verified (run) |
| Backend enforcement: `JWTAuthentication` + `IsAuthenticated`, then per-query ownership filters | views.py | Verified (code), Verified (run) |
| Frontend "route protection": no guard component; pages fetch data and the interceptor redirects to `/login` when no session can be recovered | `lib/api.ts`, `app/page.tsx` | Verified (code) |

---

## 8. PWA implementation inventory

| Piece | Implementation | Status |
|---|---|---|
| Manifest | [app/manifest.ts](../../frontend/app/manifest.ts) → served at `/manifest.webmanifest`; `display: standalone`, theme `#2C302E`, icons 192, 512, maskable 512 | Verified (code) |
| Service worker source | [app/sw.ts](../../frontend/app/sw.ts) using `Serwist` | Verified (code) |
| Build output | `public/sw.js` (generated; **committed to git**) | Verified (git) |
| Registration | Automatic by `@serwist/next` (`register` defaults to `true`) | Verified (code) — read from the installed package's type definitions |
| Disabled in development | `disable: process.env.NODE_ENV !== "production"` | Verified (code) |
| Precache | Build assets from `self.__SW_MANIFEST` + `/offline` (revision `"1"`) | Verified (code) |
| Runtime caching | **None** — `runtimeCaching: []`, deliberately, so authenticated pages and API data are never cached | Verified (code) |
| Offline behaviour | Navigation requests that fail fall back to `/offline`; data does **not** work offline; no offline writes, no background sync, no push notifications | Verified (code) |
| Update behaviour | `skipWaiting: true`, `clientsClaim: true`, `navigationPreload: true`; `@serwist/next` also reloads on reconnect (`reloadOnOnline` default) | Verified (code) |
| Apple support | `appleWebApp` metadata + `app/apple-icon.png` | Verified (code) |

---

## 9. Deployment inventory

| Item | Value | Status |
|---|---|---|
| Frontend URL | `https://spendlog-v2.vercel.app` | Verified (code) (CORS list) |
| Backend host | Render; `RENDER_EXTERNAL_HOSTNAME` appended to `ALLOWED_HOSTS` | Verified (code) |
| Backend WSGI entry point | `backend.wsgi.application` | Verified (code) |
| Gunicorn start command, build command, Python version on Render | Not in repo | Not verifiable from repo |
| Vercel project settings (root directory `frontend`, env vars) | Not in repo | Not verifiable from repo |
| Static files | `collectstatic` → `backend/staticfiles/`, served by WhiteNoise with `CompressedManifestStaticFilesStorage` | Verified (code); `staticfiles/` exists locally and is git-ignored |
| Environment variables (names only) | Backend: `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `RENDER_EXTERNAL_HOSTNAME`, `USE_SUPABASE`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`. Frontend: `NEXT_PUBLIC_API_URL` (inlined at build time), `NODE_ENV` | Verified (code) |
| `DEBUG` default | `"True"` when the variable is missing — production must set `DEBUG=False` explicitly | Verified (code) |
| CORS | Explicit allow-list: localhost:3000, 127.0.0.1:3000, one LAN IP, the Vercel URL | Verified (code) |
| CSRF | `CsrfViewMiddleware` present; not relevant to the API because DRF only enforces CSRF with `SessionAuthentication`, which is not configured | Verified (code) + DRF behaviour |
| HTTPS hardening settings (`SECURE_SSL_REDIRECT`, `SECURE_PROXY_SSL_HEADER`, HSTS, secure cookies) | Not configured | Verified (code) |

---

## 10. Test inventory

| Test class | Tests | What it proves |
|---|---|---|
| `TransactionQueryCountTests` | 5 | List/detail query counts stay constant (≤ 4) as data grows; payload fields; PATCH response reflects added/removed splits; create response includes names |
| `ContactBalanceTests` | 19 | Balance counts only remaining amounts; tab membership (partial rows appear in both); newest-first sort; data isolation; 404 without leaking data; settle-all; statement filters, date bounds (from inclusive, to exclusive) and bad parameters; query count ≤ 3 |
| `TransactionCreateValidationTests` | 4 | Foreign contacts rejected as payer or participant; own contact accepted; creation costs exactly one extra query per participant |
| `IndividualTransactionValidationTests` | 4 | Foreign contact rejected by API (404) and by serializer; validation runs with zero queries |
| `ProfileBalanceTests` | 4 | Per-contact netting and sort by size; settled and cancelled-out contacts hidden; other users excluded; ≤ 3 queries |
| `DataIntegrityRegressionTests` (added in `646b8bd`) | 6 | Contact with lend/borrow entries cannot be deleted (400, F3); `"abc"`/`"NaN"`/`"Infinity"` settle amounts give 400 on both settle endpoints (F4); negative splits and a zero total are rejected while a payer's ₹0 share is accepted (F20); a settled participant's amount cannot change (F1); the old payer is removed on a payer change (F18). The F1/F18 tests check that the **stored** splits still sum to the total. |

Run result (Verified (run), 2026-12-01, Python 3.14, SQLite test database, `USE_SUPABASE=False`): **Ran 42 tests — OK.** (Previous run: 2026-11-07, 36 tests — OK.)

Not tested: signup, login, refresh, logout, contact create/rename, successful split settle/unsettle, individual settle/unsettle/delete, transaction delete. (Contact delete and the settle endpoints' bad-input paths are now covered by `DataIntegrityRegressionTests`.) `makemigrations --check --dry-run` reports **No changes detected** (models and migrations are in sync). `check --deploy` (with `DEBUG=False`) reports 4 warnings: `security.W004` (HSTS), `W008` (SSL redirect), `W012` (session cookie secure), `W016` (CSRF cookie secure). No frontend tests exist. `tsc --noEmit` passes; ESLint reports 8 errors (`no-explicit-any` ×2, `react-hooks/set-state-in-effect` ×4, `no-html-link-for-pages` ×1 on the offline page, 1 in generated `public/sw.js`) and 85 warnings (69 of them in `public/sw.js`).

> **Important:** `backend/.env` currently sets `USE_SUPABASE=True`. Running `python manage.py test` with that file in place makes Django create a `test_<name>` database on the Supabase server. The audit ran tests with `USE_SUPABASE=False` exported in the shell (python-dotenv does not override variables that are already set). See [12_TESTING_AND_DEBUGGING/04_TEST_DATABASE_AND_ISOLATION.md](../12_TESTING_AND_DEBUGGING/04_TEST_DATABASE_AND_ISOLATION.md).

---

## 11. Optimization inventory

| Optimization | Commit | Evidence |
|---|---|---|
| `get_user_transactions()` adds `select_related("payer_user", "payer_contact")` and `prefetch_related("splits__user", "splits__contact")` | `16b79a8` (2026-10-29) | Measured during the audit on local SQLite, 3 splits per transaction: **old queryset 42 queries at 10 transactions, 202 at 50; current endpoint 4 at both** (Verified (run)) |
| Re-fetch after create/update so the response uses the optimized queryset | `16b79a8` | Code comment + `test_patch_response_reflects_new_and_removed_splits`; transaction detail **10 → 4 queries** with 6 splits (Verified (run)) |
| Ownership checks use `owner_id != user.id` instead of `owner != user` (no extra query to load the owner) | `16b79a8` | `test_own_contact_validates_without_queries` asserts 0 queries |
| `balance_view` reads each split once and filters tabs in Python instead of issuing extra filtered queries | `16b79a8` | **109 → 3 queries** on the audit dataset (old views from `423c7d1` vs current, same data, same balance result) (Verified (run)); test asserts ≤ 3 |
| `profile_balance_view` gains `select_related` | `9f8923c` (2026-10-28) | **164 → 2 queries** on the audit dataset, same result (Verified (run)); test asserts ≤ 3 |
| `TransactionSplit.objects.bulk_create` in `create()` | present at audit | `test_query_count_grows_by_one_per_participant` (one PK lookup per participant during validation) |
| Shared refresh promise (one refresh call for many parallel 401s) | `9f8923c` | Code |
| TanStack Query caching on all pages; `staleTime` raised to 2 min, `gcTime` 10 min | `5bac818`, `dde5ef7` (2026-10-28) | Code; no timing measurements in the repo |
| Supabase port default changed 5432 → 6543 (pooler port) | `9f8923c` | Code; no latency measurements in the repo |

There is **no request-timing middleware, no SQL logging configuration, no django-debug-toolbar, and no stored benchmark output** in the repository. No production latency numbers exist anywhere in the repo; the handbook never invents any.

---

## 12. Confirmed features

1. Signup, login, logout (refresh-token blacklisting), silent token refresh.
2. Contacts: create, list, search, sort A→Z/Z→A, rename, delete (blocked when the contact is in a split or has a lend/borrow entry).
3. Group expense transactions: one payer (you or a contact), many participants, equal / amount / percentage split modes in the UI, calculator-style amount entry, inline contact creation.
4. Transaction list grouped by day with search (note, amount, names, "you") and four sort orders.
5. Transaction detail with settlement progress; settle partially, settle completely, unsettle.
6. Settlement-aware transaction editing (total and payer lock after real settlement; settled participants cannot be removed and their amounts cannot change; positive total and non-negative shares required).
7. Transaction delete (splits cascade).
8. Individual lend/borrow entries per contact: create, settle (partial/complete), unsettle, delete (only if unsettled).
9. Per-contact balance and ledger with Unsettled / Settled tabs, search, sort.
10. "Settle Net Balance" — settle everything with a contact in one action.
11. Profile: overall balance, total lent/borrowed, pending settlements by contact with filters.
12. Share statement: status + date-range filters, WhatsApp text (monospace table), copy to clipboard, PNG image via Web Share API or download.
13. Installable PWA with offline fallback page.

---

## 13. Missing, unclear or risky areas (verified findings)

These were recorded as observations during the audit. Items fixed since then are marked **✅ Fixed in `<hash>`** and kept for study. Each item is explained in [14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md](../14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md).

| # | Finding | Evidence |
|---|---|---|
| F1 | *Was:* editing the amount of an already-settled non-payer participant was silently ignored, so stored split amounts could stop adding up to the total (probe: total 30, stored splits 25). Cause: an unreachable `raise`. *Now:* 400 "Amount for an already-settled participant cannot be changed."; the payer's amount stays editable ([serializers.py:368-395](../../backend/accounts/serializers.py#L368-L395)). | ✅ Fixed in `646b8bd` — Verified (run) |
| F2 | Creating a second contact with the same name returns **500** (database `IntegrityError`) instead of 400 — the serializer skips the unique check because `owner` is read-only. | Verified (run) |
| F3 | *Was:* deleting a contact that had lend/borrow entries but no splits returned **500** (`ProtectedError`). *Now:* 400 with the same message as the split case. | ✅ Fixed in `646b8bd` — Verified (run) |
| F4 | *Was:* a non-numeric settle amount (e.g. `"abc"`) returned **500** (`decimal.InvalidOperation`). *Now:* the shared `parse_amount()` helper returns 400 for non-numeric, `NaN` and `Infinity` amounts. | ✅ Fixed in `646b8bd` — Verified (run) |
| F5 | Signup does not run Django's password validators (`"1"` is accepted), and DRF trims leading/trailing spaces from passwords at signup while login does not. | Verified (run) |
| F6 | Deleting a transaction that has settlement activity is allowed (204). The UI asks for confirmation only. | Verified (run) |
| F7 | A login request sent while a stale access token is in `localStorage` gets 401 from `JWTAuthentication` (even though login is `AllowAny`); the interceptor's refresh-and-retry usually hides this. | Verified (run) |
| F8 | Create modal: choosing a contact as payer does not add them to the participants; the backend then rejects with "The payer must appear exactly once in the splits" and the modal only logs the error to the console. The edit modal *does* add a new payer automatically. | Verified (code) + Verified (run) for the backend message |
| F9 | Several handlers only `console.error` on failure (settle/unsettle, contact create/update), so the user sees no feedback. | Verified (code) |
| F10 | Tokens in `localStorage` are readable by any script on the page (XSS exposure); access tokens remain valid for up to 10 minutes after logout. | Verified (code), Verified (run) |
| F11 | `DEBUG` defaults to `True` if the env var is missing; no HTTPS hardening settings. | Verified (code) |
| F12 | `GET /transactions/` has no ordering in the query (no `order_by`, no `Meta.ordering`); the frontend sorts client-side. | Verified (code) |
| F13 | `CurrentUser` type in the modals expects `username`, but `/protected/` returns `user`; harmless today because the UI prints "ME". | Verified (code) |
| F14 | Leftovers: debug `print()` in `individual_transaction_list`, bare `except:` in `LogoutAPI`, duplicate imports in views.py, unused `django.shortcuts.render` import, three unlinked legacy pages, unused `getContact`. | Verified (code) |
| F15 | `public/sw.js` is a generated build artifact but is committed, which is why it appears in many commits and in ESLint output. | Verified (git) |
| F16 | Git history contains the original development `SECRET_KEY` from `startproject`, hard-coded in `settings.py` until commit `7ead30f` (2026-04-29) moved it to `.env`. Treat that value as public; production must use a different key. | Verified (git) — value deliberately not reproduced |
| F17 | Amounts use two JSON formats: model `DecimalField`s serialize as strings (`"30.00"`), while computed `Decimal`s (method fields, balance/statement/profile dicts) serialize as floats (`10.0`), and an empty sum is the integer `0`. | Verified (run) — real rendered JSON |
| F18 | *Was:* changing the payer while also removing the *old* payer from the splits left the old payer's auto-settled split in place (probe: total 20, stored splits 30). Reachable from the edit modal. *Now:* the old payer's split is deleted. | ✅ Fixed in `646b8bd` — Verified (run) for the API; UI path Verified (code) |
| F19 | A wrong password at login returns 401; the Axios response interceptor treats it as an expired session and, with no refresh token stored, clears storage and sets `window.location.href = "/login"`, reloading the login page. The error toast and the typed username are most likely lost. | Verified (code); browser effect inferred |
| F20 | *Was:* a transaction with a negative split (you 150 / alice −50, total 100) or a total ≤ 0 was accepted (201). Found 2026-12-01. *Now:* 400; zero shares remain allowed. | ✅ Fixed in `646b8bd` — Verified (run) |

---

## 14. Existing documentation found and how it was used

| File | Date | State | How the handbook uses it |
|---|---|---|---|
| [README.md](../../README.md) | last changed 2026-08-28 | Validation rules, atomic creation and the "Transaction vs TransactionSplit" explanation are still accurate. The status table marks the Balance Engine and Dashboard as not started, the structure section shows `contacts/` outside `(main)` and an `accounts/urls.py` that does not exist. | Accurate parts reused and credited in the transaction chapters; outdated parts corrected here. The file itself was not edited. |
| [CODEBASE_STATE.md](../../CODEBASE_STATE.md) | 2026-08-15 | Accurate for August (it predates transactions endpoints, settlement, PWA, deployment). Its note that `djangorestframework_simplejwt` was missing from requirements was fixed on 2026-10-17. | Used as historical evidence in [01_PROJECT_EVOLUTION](../01_PROJECT_EVOLUTION/01_PROJECT_TIMELINE.md). |
| `# File Tree: SpendLog-V2.md` | 2026-08-17 | August snapshot | Historical evidence only. |
| `frontend/AGENTS.md`, `frontend/CLAUDE.md` | — | Warn that Next.js 16 differs from older versions | Next.js explanations were checked against the docs bundled in `node_modules/next/dist/docs`. |

---

## 15. How to keep this inventory current

1. After a meaningful change, update the relevant section here **first**.
2. Update the affected chapters (each chapter lists its source files at the top, so search the handbook for the file you changed).
3. Add a line to [14_APPENDICES/07_DOCUMENTATION_CHANGELOG.md](../14_APPENDICES/07_DOCUMENTATION_CHANGELOG.md).
4. Re-run the backend tests (with `USE_SUPABASE=False`) and update §10.
5. If a finding in §13 is fixed, mark it fixed (with the commit hash) rather than deleting it — the history is useful study material.
