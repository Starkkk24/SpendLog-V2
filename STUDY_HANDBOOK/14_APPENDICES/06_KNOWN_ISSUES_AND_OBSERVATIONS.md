# Appendix 06 — Known Issues and Observations

> Findings from the 2026-11-07 audit of commit `8e648b9`. **Nothing was changed in the application.** Each item states the evidence, the impact, and a suggested fix. Use them as study material and as a backlog (milestone M9). When you fix one, mark it **Fixed in `<hash>`** here and in [PROJECT_INVENTORY.md §13](../00_START_HERE/PROJECT_INVENTORY.md) rather than deleting it.

Severity: **High** = wrong money data or a security exposure if triggered · **Medium** = wrong behaviour users can hit · **Low** = robustness or tidiness.

---

## Data integrity

### F1 — Settled participant's new amount silently ignored · High · Verified (run)
- **Where:** [serializers.py:363-381](../../backend/accounts/serializers.py#L363-L381), reconcile step in `update()`.
- **What:** the check meant to reject changing a settled participant's amount is unreachable (it follows a `raise` inside the `if incoming_split is None:` block). The reconcile step then skips settled participants. `validate()` already checked the *incoming* amounts summed to the total.
- **Impact:** via the API, stored splits stop summing to the total (probe: total 30, splits 25). The edit modal prevents it in the UI.
- **Fix:** dedent the block and guard with `if incoming_split["amount"] != existing_split.amount:`; add a final "stored sum == total" check inside `atomic()`.

### F18 — Old payer's split kept when removed during a payer change · High · Verified (run)
- **Where:** removal loop at the end of `update()`.
- **What:** splits are only deleted when `settled_amount == 0`; the old payer's split still carries its auto-settlement.
- **Impact:** stored splits sum to more than the total (probe: 20 vs 30); reachable from the edit modal.
- **Fix:** treat the old payer's auto-settlement as removable when `payer_changed`; same final sum check as F1.

### F6 — Transactions with settlement activity can be deleted · Medium · Verified (run)
- **Where:** `transaction_detail` DELETE.
- **Impact:** repayment history disappears; inconsistent with individual entries, which are protected.
- **Fix:** refuse (400) when any non-payer split has `settled_amount > 0`, or require an explicit "force".

## Unhandled errors (500 instead of 400)

### F2 — Duplicate contact name · Medium · Verified (run)
- **Cause:** `owner` is read-only, so DRF skips the `(owner, name)` unique validator; the database raises `IntegrityError`.
- **Fix:** `validate_name()` with `context={"request": request}` from both contact views.

### F3 — Deleting a contact that only has lend/borrow entries · Medium · Verified (run)
- **Cause:** pre-check covers splits only; `IndividualTransaction.contact` is `PROTECT`.
- **Fix:** also check `contact.individual_transactions.exists()`, or catch `ProtectedError`.

### F4 — Non-numeric settle amount · Low · Verified (run)
- **Cause:** `Decimal("abc")` raises `decimal.InvalidOperation`, not caught by `except (ValueError, TypeError)`.
- **Fix:** `except (InvalidOperation, ValueError, TypeError)` in both settle views; better, a shared parser.

## Authentication and session

### F19 — Wrong password reloads the login page · Medium · Verified (code)
- **Cause:** `LoginAPI` returns 401; the response interceptor treats every non-refresh 401 as an expired session and, with no refresh token, sets `window.location.href = "/login"`.
- **Impact:** the error toast and typed username are likely lost (browser effect inferred).
- **Fix:** skip refresh handling for `/login/` and `/signup/` in `lib/api.ts`, or return 400 for bad credentials.

### F7 — Stale token breaks `AllowAny` views · Low · Verified (run)
- **Cause:** `JWTAuthentication` runs on every view; an invalid header → 401 before the view.
- **Fix:** `authentication_classes = []` on `LoginAPI` and `SignupAPI`.

### F5 — Password rules · Medium · Verified (run)
- Signup does not run `AUTH_PASSWORD_VALIDATORS` (`"1"` accepted); DRF trims leading/trailing spaces from passwords at signup but login does not trim.
- **Fix:** `validate_password()` in `SignupSerializer.validate`; `trim_whitespace=False` on both password fields.

### F10 — Token storage and revocation · Medium · Verified (code/run)
- Tokens in `localStorage` (XSS-readable); access tokens valid ≤ 10 min after logout.
- **Fix options:** `HttpOnly` refresh cookie; shorter access lifetime; per-user revocation timestamp.

## Frontend behaviour

### F8 — Contact payer not added to participants · Medium · Verified (code + run)
- **Where:** `CreateTransactionModal`.
- **Impact:** server 400 "The payer must appear exactly once in the splits."; the modal only logs it.
- **Fix:** auto-add the payer (as the edit modal's `changePayer` does) and show server errors.

### F9 — Silent failures · Medium · Verified (code)
- Settle/unsettle, settle-all, delete individual, contact create/rename, create transaction (server errors) only `console.error`.
- **Fix:** toast with `apiError(error.response?.data)`.

### F13 — `CurrentUser` type mismatch · Low · Verified (code)
- Modals type `/protected/` as `{id, username}`; it returns `{message, id, user}`.
- **Fix:** shared response types.

## API consistency

### F17 — Two number formats for amounts · Low · Verified (run)
- Model `DecimalField`s → strings; computed `Decimal`s (method fields, view dicts, settle responses) → floats; an empty sum → `0`.
- **Fix:** declare computed fields as `serializers.DecimalField(read_only=True)`, or return `str(value)` in dicts.

### F12 — Unordered transaction list · Low · Verified (code)
- **Fix:** `order_by("-transaction_datetime", "-created_at")` in `get_user_transactions`.

### Split endpoints reveal existence (403 vs 404) · Low · Verified (code)
- See security review S10.

## Configuration and repository hygiene

### F11 — `DEBUG` defaults to `True`; HTTPS settings missing · High if misconfigured · Verified (code/run)
- `check --deploy` warns W004, W008, W012, W016.
- **Fix:** default `DEBUG` to `False`; add the production security block ([09_SECURITY_REVIEW.md](../05_AUTHENTICATION_AND_SECURITY/09_SECURITY_REVIEW.md)).

### Local `.env` targets Supabase · Medium · Verified (code)
- `USE_SUPABASE=True` in `backend/.env` makes local runs, migrations and tests use the remote server.
- **Fix:** keep the local default on SQLite; export the flag only when intended.

### F16 — Old development `SECRET_KEY` in git history · High if reused · Verified (git)
- **Fix:** confirm production uses a different key.

### F14 — Leftovers · Low · Verified (code)
- Debug `print` in `individual_transaction_list`; bare `except:` in `LogoutAPI`; duplicate and unused imports (`Response` ×3, `APIView` ×2, `RefreshToken` ×2, `render`, `Q`/`Sum` in serializers); unused `getContact`, `getProtectedData` duplicate; `cmdk` and several unused helpers in the create modal and keypad; three unlinked legacy pages; `TIndividualTransactionAdmin` typo; file name `EditTransactionModel.tsx`.

### F15 — Generated `public/sw.js` committed · Low · Verified (git)
- Stale since `5bac818`; linted by ESLint (70 problems).
- **Fix:** add to `frontend/.gitignore` and ESLint ignores.

### Token table growth · Low · Verified (code)
- `token_blacklist_outstandingtoken` gains a row per login; nothing runs `flushexpiredtokens`.

## Documentation drift

| Document | Drift |
|---|---|
| `README.md` | Balance engine and dashboard listed as not started; structure mentions `accounts/urls.py` and top-level `contacts/` routes that do not exist |
| `CODEBASE_STATE.md` | August snapshot (no transactions endpoints, simplejwt missing from requirements — both since changed) |
| `# File Tree: SpendLog-V2.md` | August snapshot |
