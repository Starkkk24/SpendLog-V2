# 09 — Request and Response Handling

> **Module:** 04 Backend · **Source file:** [backend/accounts/views.py](../../backend/accounts/views.py)

How SpendLog's views read input, decide status codes and shape output — with the real response bodies captured during the audit.

---

## 1. Reading input

| Source | Accessor | Type | SpendLog examples |
|---|---|---|---|
| JSON body | `request.data` | dict-like | `request.data.get("username")`, `request.data.get("complete", False)`, `request.data.get("amount")` |
| Query string | `request.query_params` | `QueryDict` (all values are **strings**) | `request.query_params.get("settled", "false")`, `.get("status", "unsettled")`, `.get("from")` |
| URL path | view parameters | converted by `<int:…>` | `pk`, `split_id`, `contact_id`, `transaction_id` |
| Identity | `request.user` | `User` | every protected view |

### Parsing query strings safely

Query parameters are always text. SpendLog converts them explicitly:

```python
# balance_view — views.py:367-368
settled_param = request.query_params.get("settled", "false")
show_settled = settled_param.lower() == "true"        # anything except "true" means False
```

```python
# statement_view — views.py:455-471
status = request.query_params.get("status", "unsettled")
if status not in ("unsettled", "settled", "all"):
    return Response({"error": "Invalid status."}, status=400)

bounds = {}
for param in ("from", "to"):
    value = request.query_params.get(param)
    if not value:
        continue
    parsed = parse_datetime(value)                     # django.utils.dateparse
    if parsed is None or timezone.is_naive(parsed):
        return Response({"error": f"'{param}' must be an ISO datetime with a timezone."}, status=400)
    bounds[param] = parsed
```

| Input | Result |
|---|---|
| `?from=2026-10-01T00:00:00Z` | accepted (aware datetime) |
| `?from=2026-10-01T00:00` | **400** — no timezone (naive) |
| `?from=yesterday` | **400** — `parse_datetime` returns `None` |
| `?status=pending` | **400** |

(All three rejections are asserted by `test_statement_rejects_bad_params`.) Requiring a timezone prevents the UTC-vs-local bug described in [01_PROJECT_EVOLUTION/07_PHASE_06_SHARING_AND_SESSION_HARDENING.md](../01_PROJECT_EVOLUTION/07_PHASE_06_SHARING_AND_SESSION_HARDENING.md).

### Parsing numbers in the body

`settle_split_view` and `settle_individual_transaction_view` accept either `{"complete": true}` or `{"amount": <number or string>}` and parse it with the shared `parse_amount()` helper (`Decimal(str(value))`, rejecting non-numeric, `NaN` and `Infinity` → 400; since `646b8bd`). Note that `request.data.get("complete", False)` uses Python truthiness — `"false"` (a non-empty string) would count as true; the frontend always sends a real boolean.

## 2. Status-code policy

| Situation | SpendLog's choice | Where |
|---|---|---|
| Read OK | 200 | default `Response(...)` |
| Created | 201 | signup, contact, transaction, individual transaction |
| Deleted | 204, empty body | contact, transaction, individual transaction |
| Invalid input | 400 + `serializer.errors` or `{"error": "…"}` | all writes |
| Business rule refused | 400 + `{"error": "…"}` | contact in use; already settled; nothing to settle; delete after settlement |
| Wrong password | 401 `{"error": "Invalid credentials"}` | `LoginAPI` |
| Not authenticated | 401 `{"detail": "…"}` | DRF |
| Object not yours | **404** for contacts, transactions, individual transactions (indistinguishable from "does not exist") | `get_object_or_404(..., owner=user)` and `.get(..., contact__owner=user)` |
| Split not yours | **403** `{"error": "You are not authorized to settle this split."}` | `settle_split_view`, `unsettle_split_view` |
| Wrong method | 405 | DRF |

> **Why 404 for "not yours"?** If a foreign id returned 403, an attacker could tell which ids exist. `test_other_users_contact_returns_404_without_data` asserts the foreign-contact response body equals the unknown-id body exactly. The split endpoints are the one place that leaks existence (403 vs 404); low risk, but inconsistent.

## 3. Two error formats

```json
// From serializers (field → list of messages)
{"username": ["A user with that username already exists."]}
{"splits": ["The total of all split amounts must equal the transaction total."]}

// From hand-written checks
{"error": "This contact cannot be deleted because they are part of existing transactions."}
{"error": "Settlement amount cannot exceed the remaining amount."}

// From DRF itself (auth, method)
{"detail": "Authentication credentials were not provided."}
{"detail": "Method \"PUT\" not allowed."}
{"detail": "Token is invalid", "code": "token_not_valid"}
```

The frontend reads them differently in different places: the contacts page and contact page look for `error.response.data.error`; the signup page looks for `data.username[0]` and `data.password[0]`; the edit modal flattens anything with `apiError()`. See [06_FRONTEND/08_ERROR_HANDLING.md](../06_FRONTEND/08_ERROR_HANDLING.md).

## 4. Response shapes

### Serializer-based

`GET /transactions/1/` (Verified (run), timestamps shortened):

```json
{
  "id": 1, "payer_user": 1, "payer_user_name": "owner", "payer_contact": null, "payer_contact_name": null,
  "total_amount": "30.00", "remaining_amount": 10.0, "note": "",
  "transaction_datetime": "2026-11-07T05:27:52Z",
  "splits": [
    {"id": 1, "user": 1, "user_name": "owner", "contact": null, "contact_name": null,
     "amount": "15.00", "settled_amount": "15.00", "remaining_amount": 0.0, "settled": true},
    {"id": 2, "user": null, "user_name": null, "contact": 1, "contact_name": "alice",
     "amount": "15.00", "settled_amount": "5.00", "remaining_amount": 10.0, "settled": false}
  ],
  "created_at": "2026-11-07T05:27:52Z"
}
```

### Hand-built dictionaries

`GET /contacts/1/balance/` (Verified (run)):

```json
{
  "contact_id": 1, "contact_name": "alice", "balance": 20.0,
  "transactions": [
    {"id": 1, "individual_transaction_id": 1, "type": "individual", "direction": "lend",
     "amount": 10.0, "date": "2026-11-07T05:27:52Z", "paid_by": "owner", "note": "",
     "settled_amount": 0.0, "remaining_amount": 10.0, "settled": false},
    {"id": 1, "split_id": 2, "type": "expense", "amount": 15.0, "date": "2026-11-07T05:27:52Z",
     "paid_by": "owner", "note": "", "settled_amount": 5.0, "remaining_amount": 10.0, "settled": false}
  ]
}
```

Notice: `id` means the *transaction* id for expenses (so the UI can link to `/transactions/<id>`) and the individual transaction id for individual rows; `split_id` / `individual_transaction_id` identify the settle target.

`GET /profile/balance/` (Verified (run)):

```json
{"profile_balance": 20.0, "lend": 20.0, "borrow": 0,
 "contacts": [{"id": 1, "name": "alice", "balance": 20.0, "open_count": 2}]}
```

## 5. Debug output left in a view

```python
# views.py:796-799 — individual_transaction_list
print("INDIVIDUAL TRANSACTION ERRORS:", serializer.errors)
```

On Render this line goes to the service logs for every failed lend/borrow submission. Harmless, but it should be removed or replaced with `logging`.

## Related chapters
- [14_APPENDICES/01_API_ENDPOINT_REFERENCE.md](../14_APPENDICES/01_API_ENDPOINT_REFERENCE.md)
- [02_SYSTEM_ARCHITECTURE/07_DATA_FLOW_ARCHITECTURE.md](../02_SYSTEM_ARCHITECTURE/07_DATA_FLOW_ARCHITECTURE.md)
