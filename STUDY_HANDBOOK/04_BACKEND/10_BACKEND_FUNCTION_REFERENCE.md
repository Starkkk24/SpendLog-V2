# 10 — Backend Function Reference

> **Module:** 04 Backend · **Source files:** `backend/accounts/views.py`, `serializers.py`, `models.py` · Use this as a lookup table; the narrative explanations are linked from each entry.

Format of each entry: **location** · purpose · inputs → output · called by → calls · queries · errors.

---

## A. Helper functions (views.py)

### `get_user_transactions(user)` — [views.py:144](../../backend/accounts/views.py#L144)
- **Purpose:** the one QuerySet for "transactions visible to this user", pre-loaded for `TransactionSerializer`.
- **In → out:** `User` → `QuerySet[Transaction]` (lazy).
- **Logic:** `filter(Q(payer_user=user) | Q(payer_contact__owner=user))` + `select_related("payer_user", "payer_contact")` + `prefetch_related("splits__user", "splits__contact")`.
- **Called by:** `transaction_list` (GET and after POST), `transaction_detail` (lookup and after PATCH).
- **Queries when evaluated:** 4, constant (Verified (run)).
- **Why it exists:** ownership scoping and N+1 prevention in one place. Change it and both endpoints change.

### `contact_splits(user, contact)` — [views.py:239](../../backend/accounts/views.py#L239)
- **Purpose:** splits that create a debt between `user` and `contact`.
- **In → out:** `User`, `Contact` → `QuerySet[TransactionSplit]`.
- **Logic:** `Q(transaction__payer_user=user, contact=contact) | Q(transaction__payer_contact=contact, user=user)` — "contact's share of what I paid" or "my share of what they paid".
- **Called by:** `contact_ledger`, `settle_contact_view`.
- **Note:** a split where *another* contact paid and this contact participated is not between you and this contact, so it is correctly excluded.

### `contact_ledger(user, contact)` — [views.py:254](../../backend/accounts/views.py#L254)
- **Purpose:** every money item between you and a contact as uniform dictionaries, newest first.
- **In → out:** `User`, `Contact` → `list[dict]`.
- **Row keys:** `id`, `split_id` *or* `individual_transaction_id`, `type` (`"expense"`/`"individual"`), `direction` (individual only), `amount` (±), `date`, `paid_by`, `note`, `settled_amount`, `remaining_amount`, `settled`.
- **Sign:** `+` when the contact owes you, `−` when you owe them.
- **Called by:** `balance_view`, `statement_view`, `settle_contact_view`.
- **Queries:** 2 (splits with `select_related("transaction")`; individual transactions).
- **Note:** the contact itself must already be ownership-checked by the caller.

### `ledger_balance(rows)` — [views.py:342](../../backend/accounts/views.py#L342)
- **Purpose:** net balance of ledger rows, counting only unsettled parts.
- **In → out:** `list[dict]` → `Decimal` (or the integer `0` when empty).
- **Logic:** `Σ (+remaining if amount > 0 else −remaining)` over rows with `remaining > 0`.
- **Called by:** `balance_view`, `statement_view`, `settle_contact_view`.
- **Queries:** none.

### `parse_amount(value)` — [views.py:577](../../backend/accounts/views.py#L577)
- **Purpose:** turn a settle amount from the request body into a usable `Decimal`. Added in `646b8bd` (fixes F4).
- **In → out:** anything → finite `Decimal`, or `None` for non-numeric input (`"abc"`, lists), `NaN` or `Infinity`.
- **Logic:** `Decimal(str(value))`, catching `InvalidOperation`, `ValueError` and `TypeError`; then `is_finite()`.
- **Called by:** `settle_split_view`, `settle_individual_transaction_view`, which turn `None` into 400 "Invalid settlement amount."
- **Queries:** none.

## B. Authentication views

### `LoginAPI.post(self, request)` — [views.py:28](../../backend/accounts/views.py#L28)
- **Route:** `POST /login/` · **Auth:** none (but see F7).
- **In:** `{username, password}` → **Out:** 200 `{access, refresh}` or 401 `{error}`.
- **Calls:** `authenticate()`, `RefreshToken.for_user()`.
- **Queries:** user lookup; `OutstandingToken` insert (blacklist app).
- **Details:** [05_CLASS_BASED_VIEWS_AND_APIVIEW.md §4](05_CLASS_BASED_VIEWS_AND_APIVIEW.md), [05_AUTHENTICATION_AND_SECURITY/04_LOGIN_AND_SIGNUP_IMPLEMENTATION.md](../05_AUTHENTICATION_AND_SECURITY/04_LOGIN_AND_SIGNUP_IMPLEMENTATION.md).

### `SignupAPI.post(self, request)` — [views.py:45](../../backend/accounts/views.py#L45)
- **Route:** `POST /signup/` · **Auth:** none.
- **In:** `{username, password, password2}` → **Out:** 201 `{message}` or 400 field errors.
- **Calls:** `SignupSerializer`.

### `protected_view(request)` — [views.py:63](../../backend/accounts/views.py#L63)
- **Route:** `GET /protected/` · **Auth:** JWT.
- **Out:** `{"message": "You are logged in", "id": <int>, "user": "<username>"}`.
- **Called by (frontend):** `getProtectedData`, `getCurrentUser`.
- **Queries:** 0 beyond the user load done by `JWTAuthentication`.

### `LogoutAPI.post(self, request)` — [views.py:76](../../backend/accounts/views.py#L76)
- **Route:** `POST /logout/` · **Auth:** none.
- **In:** `{refresh}` → **Out:** 200 `{message}` or 400 `{error: "Invalid token"}` (bare `except`).
- **Calls:** `RefreshToken(token)`, `.blacklist()`.

### `TokenRefreshView` (SimpleJWT)
- **Route:** `POST /refresh/` · **In:** `{refresh}` → **Out:** 200 `{access}` or 401 `{detail, code: "token_not_valid"}`.

## C. Contact views

### `contact_list(request)` — [views.py:88](../../backend/accounts/views.py#L88)
- **Routes:** `GET`, `POST /contacts/` · **Auth:** JWT.
- **GET:** `Contact.objects.filter(owner=request.user)` → list (1 query, unordered — the page sorts).
- **POST:** `{name}` → `ContactSerializer` → `save(owner=request.user)` → 201. Duplicate name → 500 (F2).

### `contact_detail(request, pk)` — [views.py:102](../../backend/accounts/views.py#L102)
- **Routes:** `GET`, `PATCH`, `DELETE /contacts/<pk>/` · **Auth:** JWT.
- **Lookup:** `get_object_or_404(Contact, id=pk, owner=request.user)`.
- **PATCH:** `partial=True`. **DELETE:** 400 if any split or any individual entry references the contact (individual entries checked since `646b8bd`, fixing F3); else 204.
- **Details:** [04_FUNCTION_BASED_VIEWS.md §5](04_FUNCTION_BASED_VIEWS.md).

## D. Transaction views

### `transaction_list(request)` — [views.py:159](../../backend/accounts/views.py#L159)
- **Routes:** `GET`, `POST /transactions/` · **Auth:** JWT.
- **GET:** `TransactionSerializer(get_user_transactions(user), many=True)`.
- **POST:** `TransactionSerializer(data, context={"request"})` → `save()` (→ `create()`) → re-fetch → 201.
- **Details:** [04_FUNCTION_BASED_VIEWS.md §6](04_FUNCTION_BASED_VIEWS.md), [07_VALIDATION_AND_SAVE_LIFECYCLE.md](07_VALIDATION_AND_SAVE_LIFECYCLE.md).

### `transaction_detail(request, pk)` — [views.py:198](../../backend/accounts/views.py#L198)
- **Routes:** `GET`, `PATCH`, `DELETE /transactions/<pk>/` · **Auth:** JWT.
- **Lookup:** `get_object_or_404(get_user_transactions(user), id=pk)`.
- **PATCH:** `partial=True`, `context` → `save()` (→ `update()`) → re-fetch (the prefetch cache is stale after split changes) → 200.
- **DELETE:** `transaction_obj.delete()` → splits cascade → 204. No settlement check (F6).

## E. Balance, statement, profile

### `balance_view(request, pk)` — [views.py:355](../../backend/accounts/views.py#L355)
- **Route:** `GET /contacts/<pk>/balance/?settled=true|false` · **Auth:** JWT.
- **Logic:** ownership lookup → `contact_ledger` → tab filter (`settled=true`: rows with `settled_amount > 0`; else rows with `remaining_amount > 0`; partially settled rows appear in both) → `ledger_balance(all rows)`.
- **Out:** `{contact_id, contact_name, balance, transactions}`. The balance is computed from **all** rows, not just the tab.
- **Queries:** 3 (contact, splits, individual) — constant (test asserts ≤ 3).

### `settle_contact_view(request, pk)` — [views.py:386](../../backend/accounts/views.py#L386)
- **Route:** `POST /contacts/<pk>/settle-all/` · **Auth:** JWT.
- **Logic:** inside `atomic()`: compute the balance being settled; bulk-update open splits and open individual entries to `settled_amount = amount` using `F("amount")`; if both updates touched 0 rows → 400 `{"error": "Nothing to settle."}`.
- **Out:** `{message, settled_balance, splits_settled, individual_settled}`.
- **Queries:** 7 including `BEGIN`/`COMMIT` (Verified (run)).
- **Note:** returning a 400 *inside* `atomic()` does not roll back — but nothing was changed in that case.

### `statement_view(request, pk)` — [views.py:437](../../backend/accounts/views.py#L437)
- **Route:** `GET /contacts/<pk>/statement/?status=&from=&to=` · **Auth:** JWT.
- **Validation:** `status` ∈ {unsettled, settled, all}; `from`/`to` must be timezone-aware ISO datetimes.
- **Filter:** status (`settled` means *fully* settled — unlike the balance tab), then `date >= from`, `date < to`.
- **Out:** `{contact_id, contact_name, balance (of the filtered rows), transactions}`.

### `profile_balance_view(request)` — [views.py:494](../../backend/accounts/views.py#L494)
- **Route:** `GET /profile/balance/` · **Auth:** JWT.
- **Logic:** nested helper `add(contact, amount)` accumulates `balance` and `open_count` per contact from (a) open splits where you paid and a contact participated, (b) open splits where your contact paid and you participated, (c) open individual entries. Contacts netting to 0 are dropped; the rest are sorted by absolute balance, largest first.
- **Out:** `{profile_balance, lend, borrow, contacts: [{id, name, balance, open_count}]}`; `lend`/`borrow` are sums of the *net* per-contact balances.
- **Queries:** 2 (Verified (run)); test asserts ≤ 3.

## F. Settlement views

### `settle_split_view(request, split_id)` — [views.py:587](../../backend/accounts/views.py#L587)
- **Route:** `POST /transaction-splits/<split_id>/settle/` · **Auth:** JWT + manual check.
- **In:** `{complete: true}` or `{amount}` → **Out:** 200 `{message, split_id, amount, settled_amount, remaining_amount, settled}`.
- **Errors:** 404 not found; 403 not a party; 400 already settled / amount missing / invalid (non-numeric, `NaN`, `Infinity` via `parse_amount`) / ≤ 0 / > remaining.
- **Details:** [04_FUNCTION_BASED_VIEWS.md §7](04_FUNCTION_BASED_VIEWS.md).

### `unsettle_split_view(request, split_id)` — [views.py:682](../../backend/accounts/views.py#L682)
- **Route:** `POST /transaction-splits/<split_id>/unsettle/` · same authorization as settle.
- **Effect:** `settled_amount = 0` regardless of how much was settled.

### `individual_transaction_list(request, contact_id)` — [views.py:734](../../backend/accounts/views.py#L734)
- **Routes:** `GET`, `POST /contacts/<contact_id>/individual-transactions/` · **Auth:** JWT.
- **Lookup:** `Contact.objects.get(id=contact_id, owner=user)` → 404 `{"error": "Contact not found."}`.
- **GET:** ordered `-transaction_datetime, -created_at` (no frontend caller).
- **POST:** `IndividualTransactionSerializer(data, context={"request", "contact"})` → `save(contact=contact)` → 201. Prints errors on failure.

### `delete_individual_transaction_view(request, transaction_id)` — [views.py:806](../../backend/accounts/views.py#L806)
- **Route:** `DELETE /individual-transactions/<id>/` · **Lookup:** `.get(id=…, contact__owner=user)` → 404.
- **Rule:** 400 if `settled_amount > 0`; else 204.

### `settle_individual_transaction_view(request, transaction_id)` — [views.py:844](../../backend/accounts/views.py#L844)
- Same input/validation ladder as `settle_split_view` (including `parse_amount`), without the 403 case (ownership is in the lookup).

### `unsettle_individual_transaction_view(request, transaction_id)` — [views.py:940](../../backend/accounts/views.py#L940)
- Sets `settled_amount = 0`.

## G. Serializer methods (serializers.py)

| Method | Line | Purpose |
|---|---|---|
| `SignupSerializer.validate` | [15](../../backend/accounts/serializers.py#L15) | Passwords must match |
| `SignupSerializer.create` | [23](../../backend/accounts/serializers.py#L23) | `create_user` (hashes password) |
| `TransactionSplitSerializer.get_user_name / get_contact_name` | [68](../../backend/accounts/serializers.py#L68) | Display names |
| `TransactionSplitSerializer.get_remaining_amount / get_settled` | [74](../../backend/accounts/serializers.py#L74) | Computed settlement state |
| `TransactionSerializer.get_remaining_amount` | [106](../../backend/accounts/serializers.py#L106) | Sum of split remainders |
| `TransactionSerializer.get_payer_user_name / get_payer_contact_name` | [112](../../backend/accounts/serializers.py#L112) | Display names |
| `TransactionSerializer.validate` | [118](../../backend/accounts/serializers.py#L118) | Total > 0, payer, participant, non-negative shares, ownership, duplicates, totals |
| `TransactionSerializer.create` | [242](../../backend/accounts/serializers.py#L242) | Atomic insert + payer auto-settlement |
| `TransactionSerializer.update` | [270](../../backend/accounts/serializers.py#L270) | Settlement locks (total, payer, settled participants' presence and amounts) + split reconciliation |
| `IndividualTransactionSerializer.get_remaining_amount` | [549](../../backend/accounts/serializers.py#L549) | Computed |
| `IndividualTransactionSerializer.validate` | [552](../../backend/accounts/serializers.py#L552) | Contact present and owned; amount > 0 |

## H. Model methods (models.py)

| Method | Returns |
|---|---|
| `Contact.__str__` | `name` |
| `Transaction.__str__` | `"<payer> - ₹<total>"` |
| `TransactionSplit.__str__` | `"<participant>: ₹<amount>"` |

## I. Repeated code worth extracting *(suggestions)*

| Repeated block | Appears in | Could become |
|---|---|---|
| Split authorization (`valid = … or …`) | `settle_split_view`, `unsettle_split_view` | `def user_can_settle(split, user) -> bool` |
| Settle amount checks (≤ 0, > remaining) | `settle_split_view`, `settle_individual_transaction_view` | `def check_settle_amount(amount, remaining) -> Response \| None`. The *parsing* half was extracted as `parse_amount()` in `646b8bd`. |
| `amount - settled_amount`, `settled_amount == amount` | serializers, `contact_ledger`, profile view, settle views | model properties `remaining_amount`, `is_settled` |
| Ownership lookups | every detail view | a mixin or helper `get_owned_contact(user, pk)` |
