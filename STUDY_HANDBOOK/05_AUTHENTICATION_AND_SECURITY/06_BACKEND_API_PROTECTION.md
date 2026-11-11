# 06 — Backend API Protection (DRF Authentication and Permissions)

> **Module:** 05 Authentication & Security · **Source files:** [settings.py:68-72](../../backend/backend/settings.py#L68-L72), [views.py](../../backend/accounts/views.py)

The backend is where SpendLog's security actually lives. This chapter covers the first two layers — "who are you?" and "are you logged in?" Ownership (the third layer) is [08_USER_OWNERSHIP_AND_DATA_ISOLATION.md](08_USER_OWNERSHIP_AND_DATA_ISOLATION.md).

---

## 1. The layers on every request

```mermaid
flowchart LR
    A["Request"] --> B["Layer 1 · Authentication<br/>JWTAuthentication<br/>(global)"]
    B --> C["Layer 2 · Permission<br/>IsAuthenticated<br/>(per view)"]
    C --> D["Layer 3 · Ownership<br/>queries scoped to request.user<br/>(per view)"]
    D --> E["Layer 4 · Business rules<br/>serializers, checks"]
```

## 2. Layer 1 — `JWTAuthentication`

Configured globally:

```python
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': ('rest_framework_simplejwt.authentication.JWTAuthentication',)
}
```

What it does, per request:

| Situation | Behaviour |
|---|---|
| No `Authorization` header | Returns "no credentials" — `request.user` becomes `AnonymousUser`. **Not** an error by itself. |
| `Authorization: Bearer <valid token>` | Verifies signature + expiry + `token_type == "access"`, loads `User` by `user_id` → `request.user` |
| Malformed, expired, refresh-type, or forged token | Raises → **401** `token_not_valid`, **even on views that allow anonymous access** (F7) |
| User deleted or inactive | 401 |

## 3. Layer 2 — `IsAuthenticated`

```python
@permission_classes([IsAuthenticated])
```

`IsAuthenticated.has_permission()` is simply `request.user and request.user.is_authenticated`. `AnonymousUser.is_authenticated` is `False` → **401** `"Authentication credentials were not provided."` (Verified (run)).

### Which views have it

| View | `IsAuthenticated`? |
|---|---|
| `protected_view`, `contact_list`, `contact_detail`, `transaction_list`, `transaction_detail`, `balance_view`, `settle_contact_view`, `statement_view`, `profile_balance_view`, `settle_split_view`, `unsettle_split_view`, `individual_transaction_list`, `delete_individual_transaction_view`, `settle_individual_transaction_view`, `unsettle_individual_transaction_view` | **Yes — all 15** |
| `LoginAPI`, `SignupAPI`, `LogoutAPI`, `TokenRefreshView` | No (must be reachable without an access token) |

Verified (code): every function view has `@permission_classes([IsAuthenticated])` directly below `@api_view` — the correct order.

### Why not a global default?

Adding this to settings would make every view require login unless it opts out:

> *Illustrative example — not SpendLog code.*
> ```python
> REST_FRAMEWORK = {
>     "DEFAULT_AUTHENTICATION_CLASSES": ("rest_framework_simplejwt.authentication.JWTAuthentication",),
>     "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
> }
> # then, on the three auth views:
> class LoginAPI(APIView):
>     permission_classes = [AllowAny]
>     authentication_classes = []          # also fixes F7
> ```

"Secure by default" means a forgotten decorator on a *new* view fails closed (401) instead of open. SpendLog's current approach works, but relies on remembering the decorator every time.

## 4. What protects each endpoint — the full matrix

| Endpoint | Layer 1 | Layer 2 | Layer 3 (ownership) | Layer 4 (rules) |
|---|---|---|---|---|
| `POST /login/` | runs (F7) | — | — | `authenticate()` |
| `POST /signup/` | runs | — | — | `SignupSerializer` |
| `POST /refresh/` | runs | — | token itself | not blacklisted, not expired |
| `POST /logout/` | runs | — | token itself | valid token |
| `GET /protected/` | ✔ | ✔ | — | — |
| `/contacts/`, `/contacts/<pk>/` | ✔ | ✔ | `owner=request.user` | unique name (DB), delete-if-unused |
| `/transactions/`, `/transactions/<pk>/` | ✔ | ✔ | `get_user_transactions(user)` | `TransactionSerializer` rules |
| `/contacts/<pk>/balance/`, `/settle-all/`, `/statement/` | ✔ | ✔ | `owner=user` | param validation |
| `/profile/balance/` | ✔ | ✔ | filters on `user` | — |
| `/transaction-splits/<id>/settle/`, `/unsettle/` | ✔ | ✔ | explicit party check (403) | amount checks |
| `/contacts/<id>/individual-transactions/` | ✔ | ✔ | `owner=user` | serializer |
| `/individual-transactions/<id>/…` | ✔ | ✔ | `contact__owner=user` | amount checks / unsettled-only delete |

## 5. Things the backend does not protect against (yet)

| Threat | Status |
|---|---|
| Brute-force password guessing on `/login/` | No throttling configured (`DEFAULT_THROTTLE_CLASSES` unset) |
| Mass signup | No throttling, no CAPTCHA |
| Very large requests (e.g. a transaction with thousands of splits) | No limit beyond Django's defaults |
| Using a stolen access token | Valid until it expires (≤ 10 min) |

## Check yourself
1. Without a header, does `JWTAuthentication` raise an error? What decides the final status?
2. Why can a bad header break `/login/` even though it allows anyone?
3. What would `DEFAULT_PERMISSION_CLASSES` change, and what else would you have to edit?

## Related chapters
- [04_BACKEND/04_FUNCTION_BASED_VIEWS.md §3–4](../04_BACKEND/04_FUNCTION_BASED_VIEWS.md)
- [08_USER_OWNERSHIP_AND_DATA_ISOLATION.md](08_USER_OWNERSHIP_AND_DATA_ISOLATION.md)
