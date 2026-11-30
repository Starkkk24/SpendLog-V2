# Appendix 01 — API Endpoint Reference

> Base URL: `NEXT_PUBLIC_API_URL` (local `http://127.0.0.1:8000`). All bodies are JSON. **Auth = JWT** means `Authorization: Bearer <access>` is required (401 without it). Response examples marked ✔ were captured from the real code during the audit; others are shape descriptions from the code. Source: [urls.py](../../backend/backend/urls.py), [views.py](../../backend/accounts/views.py).

---

## Authentication

### `POST /signup/` — create an account · Auth: none
```json
// request
{"username": "alice", "password": "secret", "password2": "secret"}
// 201 ✔
{"message": "User created successfully"}
// 400 ✔ (examples)
{"username": ["A user with that username already exists."]}
{"password": ["Password do not match."]}
{"username": ["This field is required."], "password": ["This field is required."], "password2": ["This field is required."]}
```

### `POST /login/` — get tokens · Auth: none (an invalid `Authorization` header → 401, F7)
```json
// request
{"username": "alice", "password": "secret"}
// 200 ✔
{"access": "eyJ…", "refresh": "eyJ…"}
// 401 ✔
{"error": "Invalid credentials"}
```

### `POST /refresh/` — new access token · Auth: none (SimpleJWT `TokenRefreshView`)
```json
// request
{"refresh": "eyJ…"}
// 200
{"access": "eyJ…"}
// 401 ✔ (malformed)
{"detail": "Token is invalid", "code": "token_not_valid"}
```

### `POST /logout/` — blacklist refresh token · Auth: none
```json
// request
{"refresh": "eyJ…"}
// 200
{"message": "Logged out"}
// 400 ✔
{"error": "Invalid token"}
```

### `GET /protected/` — who am I · Auth: JWT
```json
// 200 ✔
{"message": "You are logged in", "id": 1, "user": "owner"}
```

## Contacts

### `GET /contacts/` · Auth: JWT
```json
// 200 ✔ (unordered)
[{"id": 1, "name": "alice", "created_at": "2026-11-07T05:27:52.439274Z", "owner": 1}]
```

### `POST /contacts/` · Auth: JWT
```json
// request
{"name": "alice"}
// 201
{"id": 1, "name": "alice", "created_at": "…", "owner": 1}
// 500 on a duplicate name for the same user (F2)
```

### `GET | PATCH | DELETE /contacts/<pk>/` · Auth: JWT · own contacts only (else 404)
| Method | Body | Success | Errors |
|---|---|---|---|
| GET | — | 200 contact | 404 `{"detail": "No Contact matches the given query."}` |
| PATCH | `{"name": "…"}` | 200 contact | 400 field errors; 500 duplicate (F2) |
| DELETE | — | 204 | 400 `{"error": "This contact cannot be deleted because they are part of existing transactions."}` when the contact is in any split **or** has any lend/borrow entry (the latter returned 500 before `646b8bd`, F3) |

## Transactions

### `GET /transactions/` · Auth: JWT · transactions you paid or your contacts paid (unordered)
Each item has the shape below.

### `POST /transactions/` · Auth: JWT
```json
// request
{
  "payer_user": 1, "payer_contact": null,
  "total_amount": "30.00", "note": "",
  "transaction_datetime": "2026-01-01T10:00:00Z",
  "splits": [
    {"user": 1, "contact": null, "amount": "15.00"},
    {"user": null, "contact": 1, "amount": "15.00"}
  ]
}
// 201 — full transaction (same shape as GET /transactions/<id>/)
// 400 examples ✔
{"payer_contact": ["You can only use your own contacts."]}
{"splits": ["You can only use your own contacts."]}
{"splits": ["The payer must appear exactly once in the splits."]}
{"total_amount": ["This field is required."], "transaction_datetime": ["This field is required."], "splits": ["This field is required."]}
```
Other `validate()` messages: "Exactly one of payer_user or payer_contact must be provided." (`non_field_errors`), "You can only select yourself.", "Each split must have exactly one user or contact.", "You can only use yourself as a user participant.", "A participant cannot appear more than once.", "The total of all split amounts must equal the transaction total."

### `GET | PATCH | DELETE /transactions/<pk>/` · Auth: JWT · own transactions only (else 404)
```json
// GET 200 ✔
{
  "id": 1, "payer_user": 1, "payer_user_name": "owner", "payer_contact": null, "payer_contact_name": null,
  "total_amount": "30.00", "remaining_amount": 10.0, "note": "",
  "transaction_datetime": "2026-11-07T05:27:52.439814Z",
  "splits": [
    {"id": 1, "user": 1, "user_name": "owner", "contact": null, "contact_name": null,
     "amount": "15.00", "settled_amount": "15.00", "remaining_amount": 0.0, "settled": true},
    {"id": 2, "user": null, "user_name": null, "contact": 1, "contact_name": "alice",
     "amount": "15.00", "settled_amount": "5.00", "remaining_amount": 10.0, "settled": false}
  ],
  "created_at": "2026-11-07T05:27:52.440318Z"
}
```
| Method | Notes |
|---|---|
| PATCH | Partial; same validation; settlement locks raise 400 with **string** values ✔: `{"total_amount": "The transaction total cannot be changed after settlement activity."}`, `{"payer": "The payer cannot be changed after settlement activity."}`, `{"splits": "A participant with settlement activity cannot be removed."}`, `{"splits": "The new payer must appear in the splits."}`, `{"splits": "Amount for an already-settled participant cannot be changed. Participant: …, existing amount: …, incoming amount: …"}` (since `646b8bd`). Returns 200 + full transaction |
| DELETE | 204; splits cascade; allowed even after settlement (F6) |

## Balances, statements, profile

### `GET /contacts/<pk>/balance/?settled=false|true` · Auth: JWT · own contact (else 404)
```json
// 200 ✔
{
  "contact_id": 1, "contact_name": "alice", "balance": 20.0,
  "transactions": [
    {"id": 1, "individual_transaction_id": 1, "type": "individual", "direction": "lend",
     "amount": 10.0, "date": "2026-11-07T05:27:52.442213Z", "paid_by": "owner", "note": "",
     "settled_amount": 0.0, "remaining_amount": 10.0, "settled": false},
    {"id": 1, "split_id": 2, "type": "expense", "amount": 15.0, "date": "…", "paid_by": "owner",
     "note": "", "settled_amount": 5.0, "remaining_amount": 10.0, "settled": false}
  ]
}
```
`amount` > 0 → the contact owes you; < 0 → you owe them. `settled=false` → rows with remaining > 0; `true` → rows with settled > 0.

### `POST /contacts/<pk>/settle-all/` · Auth: JWT
```json
// 200
{"message": "Balance settled successfully.", "settled_balance": 15.0, "splits_settled": 2, "individual_settled": 2}
// 400
{"error": "Nothing to settle."}
```

### `GET /contacts/<pk>/statement/?status=unsettled|settled|all&from=<ISO>&to=<ISO>` · Auth: JWT
- `status` default `unsettled`; `settled` = fully settled only. `from` inclusive, `to` exclusive; both must include a timezone.
- 200: same shape as `/balance/` (balance computed from the filtered rows).
- 400: `{"error": "Invalid status."}`, `{"error": "'from' must be an ISO datetime with a timezone."}`

### `GET /profile/balance/` · Auth: JWT
```json
// 200 ✔
{"profile_balance": 20.0, "lend": 20.0, "borrow": 0,
 "contacts": [{"id": 1, "name": "alice", "balance": 20.0, "open_count": 2}]}
```

## Settlement

### `POST /transaction-splits/<split_id>/settle/` · Auth: JWT + party check
```json
// request (one of)
{"amount": 50}
{"complete": true}
// 200 — a hand-built dict, so the Decimals are rendered as JSON numbers (F17)
{"message": "Split settled successfully.", "split_id": 7, "amount": 150.0, "settled_amount": 150.0,
 "remaining_amount": 0.0, "settled": true}
```
Errors: 404 `{"error": "Split not found."}` · 403 `{"error": "You are not authorized to settle this split."}` · 400 "This split is already fully settled." / "Settlement amount is required." / "Invalid settlement amount." / "Settlement amount must be greater than zero." / "Settlement amount cannot exceed the remaining amount." (also for non-numeric strings, `"NaN"` and `"Infinity"`, which returned 500 before `646b8bd`, F4).

### `POST /transaction-splits/<split_id>/unsettle/` · Auth: JWT + party check
200 `{"message": "Split unsettled successfully.", "split_id": …, "amount": …, "settled_amount": 0, "remaining_amount": …, "settled": false}`

## Individual (lend / borrow)

### `GET | POST /contacts/<contact_id>/individual-transactions/` · Auth: JWT · own contact (else 404 `{"error": "Contact not found."}`)
```json
// POST request
{"direction": "lend", "amount": "25.00", "note": "", "transaction_datetime": "2026-01-01T10:00:00Z"}
// 201
{"id": 1, "contact": 1, "contact_name": "alice", "direction": "lend", "amount": "25.00",
 "settled_amount": "0.00", "remaining_amount": 25.0, "note": "", "transaction_datetime": "…", "created_at": "…"}
// 400 ✔
{"amount": ["Amount must be greater than zero."]}
{"direction": ["\"gift\" is not a valid choice."]}
```
GET returns a list ordered by `-transaction_datetime, -created_at` (no frontend caller).

### `POST /individual-transactions/<id>/settle/` and `/unsettle/` · Auth: JWT · own (else 404)
Same body and validation as split settlement; responses use `transaction_id` instead of `split_id`.

### `DELETE /individual-transactions/<id>/` · Auth: JWT · own (else 404)
204, or 400 `{"error": "This transaction cannot be deleted because settlement activity has already occurred."}`.

## Admin
`/admin/` — Django admin (session login, staff only).
