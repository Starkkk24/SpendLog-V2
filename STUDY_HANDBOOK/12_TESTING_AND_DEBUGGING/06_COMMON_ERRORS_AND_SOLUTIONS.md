# 06 — Common Errors and Solutions

> **Module:** 12 Testing & Debugging · Errors you are likely to meet with this codebase, grouped by where they appear. Production-specific issues: [11_DEPLOYMENT_AND_PRODUCTION/09_PRODUCTION_DEBUGGING.md](../11_DEPLOYMENT_AND_PRODUCTION/09_PRODUCTION_DEBUGGING.md). Known code issues: [14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md](../14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md).

---

## 1. Backend — starting up

| Error | Cause | Solution |
|---|---|---|
| `ImportError: Couldn't import Django…` | Virtualenv not active | `source backend/venv/bin/activate` (or `venv\Scripts\activate`) |
| `ValueError: SECRET_KEY must be set in environment variables.` | No `SECRET_KEY` in `backend/.env` or the shell | Add one (see [06_ENVIRONMENT_VARIABLES.md](../11_DEPLOYMENT_AND_PRODUCTION/06_ENVIRONMENT_VARIABLES.md)) |
| `KeyError: 'DB_NAME'` | `USE_SUPABASE=True` without database variables | Set them, or use `USE_SUPABASE=False` |
| `ModuleNotFoundError: rest_framework_simplejwt` | Packages not installed in this venv | `pip install -r requirements.txt` |
| `You have N unapplied migration(s)` | New migrations not applied | `python manage.py migrate` (check which database first!) |
| `OperationalError: could not connect to server` / timeout | Supabase unreachable, paused, or wrong credentials | Dashboard; network; or switch to SQLite locally |

## 2. Backend — responses

| Response | Typical cause in SpendLog |
|---|---|
| 400 HTML "Bad Request (400)" | `Host` not in `ALLOWED_HOSTS` (e.g. a new LAN IP) |
| 400 JSON `{"splits": [...]}` | Transaction rules (sum, payer in splits, duplicates, ownership) |
| 400 JSON `{"error": "Nothing to settle."}` | Settle-all with no open items |
| 401 `"Authentication credentials were not provided."` | No `Authorization` header |
| 401 `"Given token not valid for any token type"` | Expired/forged access token, or a refresh token sent as access |
| 401 `{"error": "Invalid credentials"}` | Wrong username/password (case-sensitive usernames!) |
| 403 `"You are not authorized to settle this split."` | Split not between you and that contact |
| 404 `"No Contact matches the given query."` | Wrong id, or another user's contact |
| 405 `Method "PUT" not allowed.` | Use PATCH |
| 500 `IntegrityError … unique_contact_per_owner` | Duplicate contact name (F2) |
| 500 `ProtectedError` | Deleting a contact that has lend/borrow entries. Fixed in `646b8bd` (F3); if you see it again, a new `PROTECT` foreign key to `Contact` is missing from the pre-check in `contact_detail` |
| 500 `decimal.InvalidOperation` | Non-numeric settle amount. Fixed in `646b8bd` (F4) via `parse_amount()`; if you see it again, some code parses a `Decimal` without that helper |
| `RuntimeError: You called this URL via POST, but the URL doesn't end in a slash` | Missing trailing `/` on a POST (DEBUG mode) |

## 3. Frontend — development

| Error | Cause | Solution |
|---|---|---|
| Requests go to `http://localhost:3000/contacts/` | `NEXT_PUBLIC_API_URL` missing in `frontend/.env.local` | Add it and **restart** `npm run dev` |
| Console: "blocked by CORS policy" | Frontend origin (e.g. a new LAN IP) not in `CORS_ALLOWED_ORIGINS` | Add `http://<ip>:3000` |
| Next.js warns about cross-origin dev requests | LAN IP not in `allowedDevOrigins` | Add it in `next.config.ts` |
| Copy button fails on the phone over Wi-Fi | Clipboard API needs HTTPS — SpendLog falls back to `execCommand("copy")`; if that fails too, you get a toast | Use HTTPS or test copy on localhost |
| `navigator.share` missing | Desktop or plain HTTP — the image downloads instead | Expected behaviour |
| "No QueryClient set, use QueryClientProvider" | Component rendered outside `Providers` | Keep pages under `app/` layouts |
| Bounced to `/login` immediately | No refresh token stored (e.g. cleared storage) | Log in again |
| Wrong password → page reloads, no message | F19 | Known issue |
| Choosing a contact as payer does nothing on save | F8 — payer not among participants; error only in console | Add the payer as a splittie |
| Hydration warnings | Reading `localStorage` during render | Read it inside `useEffect` (as `app/page.tsx` does) |

## 4. Frontend — build and tooling

| Message | Meaning |
|---|---|
| ESLint `react-hooks/set-state-in-effect` (4×) | Effects that immediately `setState`; works, but React prefers derived state |
| ESLint `@typescript-eslint/no-explicit-any` (2×) | `catch (error: any)` in two pages |
| ESLint `@next/next/no-html-link-for-pages` (offline page) | Intentional full reload; see [08_PWA/02_SPENDLOG_PWA_IMPLEMENTATION.md §5](../08_PWA/02_SPENDLOG_PWA_IMPLEMENTATION.md) |
| ~70 ESLint problems in `public/sw.js` | Generated minified file being linted; add `public/sw.js` to ESLint's ignores |
| Turbopack errors with Serwist | Keep the `--webpack` flag |

## 5. Data surprises

| Surprise | Explanation |
|---|---|
| A balance does not include a bill another contact paid for a third contact | By design — only debts involving *you* are tracked |
| A partially settled item appears in both tabs | By design (tested) |
| Statement "Settled" shows fewer rows than the Settled tab | Statement uses *fully* settled; the tab uses *any* settlement |
| `remaining_amount` is a number but `amount` is a string | F17 |
| Renamed contact still shows the old name in a transaction | Cache staleness; refreshes within 2 minutes or on the next invalidation |
| Times look 5½ hours off | A datetime sent without an offset (bypassing `toApiDateTime`) is read as UTC |
