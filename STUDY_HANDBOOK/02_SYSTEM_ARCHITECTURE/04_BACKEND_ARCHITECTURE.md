# 04 — Backend Architecture

> **Module:** 02 System Architecture · **Source files:** `backend/backend/*.py`, `backend/accounts/*.py`
> Deep dives: [04_BACKEND](../04_BACKEND/01_DJANGO_PROJECT_STRUCTURE.md)

---

## 1. The classic Django/DRF layering — and SpendLog's version of it

```mermaid
flowchart TD
    REQ["HTTP request"] --> WSGI["wsgi.py · application"]
    WSGI --> MW["Middleware (settings.MIDDLEWARE)"]
    MW --> URL["urls.py · urlpatterns"]
    URL --> V1["Class views<br/>LoginAPI · SignupAPI · LogoutAPI<br/>TokenRefreshView (SimpleJWT)"]
    URL --> V2["Function views with @api_view<br/>contact_*, transaction_*, balance_view,<br/>statement_view, settle_*, unsettle_*, …"]
    V2 --> H["Helpers in views.py<br/>get_user_transactions · contact_splits<br/>contact_ledger · ledger_balance"]
    V1 --> S["serializers.py"]
    V2 --> S
    H --> M["models.py · ORM"]
    S --> M
    V2 --> M
    M --> DB[("Database")]
    V1 --> RESP["DRF Response → JSON"]
    V2 --> RESP
```

**What to notice:**
1. **One app, one URL file.** There is no `accounts/urls.py`; every route is in `backend/backend/urls.py`.
2. **Views talk to models directly** as well as through serializers. Read endpoints that return computed data (balances, statements, profile) skip serializers entirely and build dictionaries.
3. **The helper functions are the closest thing to a service layer.** They are plain functions in `views.py` that return QuerySets or lists of dicts and are shared by several views.

## 2. Where each responsibility lives

| Responsibility | Where | Example |
|---|---|---|
| Identify the user | `JWTAuthentication` (configured globally) | Reads `Authorization: Bearer …`, sets `request.user` |
| Require login | `@permission_classes([IsAuthenticated])` per view | Every domain view |
| Restrict to own data | The view's query | `get_object_or_404(Contact, id=pk, owner=request.user)` |
| Restrict a split to its participants | Manual check in `settle_split_view` / `unsettle_split_view` | Returns 403 |
| Validate input shape | Serializer fields | `DecimalField`, `ChoiceField` for `direction` |
| Validate business rules | `Serializer.validate()` | Exactly one payer, splits sum to total |
| Multi-row writes | `Serializer.create()/update()` inside `transaction.atomic()` | Transaction + splits |
| Computed read models | Helpers + views | `contact_ledger`, `profile_balance_view` |
| Integrity backstop | Database constraints | `unique_contact_per_owner`, `PROTECT` foreign keys |

## 3. Request pipeline in detail

| Stage | Component | What happens | Can stop the request with… |
|---|---|---|---|
| 1 | Gunicorn (prod) / `runserver` (dev) | Accepts the TCP connection, calls `application(environ, start_response)` | — |
| 2 | `CorsMiddleware` | Answers `OPTIONS` preflights; adds `Access-Control-Allow-Origin` for allowed origins | Preflight response |
| 3 | `SecurityMiddleware` | Security headers (most HTTPS options are off in SpendLog) | — |
| 4 | `WhiteNoiseMiddleware` | Serves `/static/…` files directly | Static file response |
| 5 | `SessionMiddleware`, `CommonMiddleware`, `CsrfViewMiddleware`, `AuthenticationMiddleware`, `MessageMiddleware`, `XFrameOptionsMiddleware` | Admin sessions; host validation (`ALLOWED_HOSTS` → 400); CSRF (DRF views are exempt); clickjacking header | 400 Bad Request (bad host) |
| 6 | URL resolver | Matches the path against `urlpatterns`; converts `<int:pk>` | 404 |
| 7 | DRF `APIView.dispatch` (also used by `@api_view`) | Wraps the request in DRF's `Request`; checks the method is allowed | 405 Method Not Allowed |
| 8 | Authentication | `JWTAuthentication.authenticate()` — only when a header is present | 401 (bad/expired token) |
| 9 | Permissions | `IsAuthenticated.has_permission()` | 401 (no credentials) |
| 10 | Your view code | Ownership query, serializer validation, ORM writes | 400 / 403 / 404 |
| 11 | `Response` rendering | DRF's JSON renderer turns dicts/Decimals/datetimes into JSON | — |
| 12 | Middleware (reverse order) | Headers added on the way out (CORS, X-Frame-Options) | — |

The same pipeline is drawn as a sequence diagram in [06_REQUEST_RESPONSE_LIFECYCLE.md](06_REQUEST_RESPONSE_LIFECYCLE.md).

## 4. View inventory by style

| Style | Views | Why this style (inferred) |
|---|---|---|
| `APIView` subclass with `post()` | `LoginAPI`, `SignupAPI`, `LogoutAPI` | Written first (Phase 1), following the common DRF tutorial pattern |
| Third-party class | `TokenRefreshView` | SimpleJWT provides it ready-made |
| `@api_view` function, several methods | `contact_list` (GET, POST), `contact_detail` (GET, PATCH, DELETE), `transaction_list`, `transaction_detail`, `individual_transaction_list` | One function per URL, branching on `request.method` |
| `@api_view` function, one method | `protected_view`, `balance_view`, `statement_view`, `profile_balance_view`, `settle_contact_view`, `settle_split_view`, `unsettle_split_view`, `settle/unsettle/delete_individual_transaction_view` | Action endpoints that do one thing |
| Not used | `GenericAPIView`, `ListCreateAPIView`, `ViewSet`, routers | — |

## 5. Data model at a glance

```mermaid
erDiagram
    User ||--o{ Contact : owns
    User ||--o{ Transaction : "pays (payer_user)"
    Contact ||--o{ Transaction : "pays (payer_contact)"
    Transaction ||--|{ TransactionSplit : "has splits"
    User ||--o{ TransactionSplit : "participates (user)"
    Contact ||--o{ TransactionSplit : "participates (contact)"
    Contact ||--o{ IndividualTransaction : "lend/borrow with"
```

Field-level detail: [07_DATABASE/02_SPENDLOG_ER_DIAGRAM.md](../07_DATABASE/02_SPENDLOG_ER_DIAGRAM.md).

## 6. Strengths and weak points of this structure

| Strength | Weak point |
|---|---|
| Very easy to find code: one `views.py`, one `urls.py` | `views.py` is 975 lines and mixes auth, CRUD, reporting and settlement |
| Ownership rules are visible right where the data is queried | The same split-authorization block is copied in `settle_split_view` and `unsettle_split_view`; the same settle-amount parsing is copied in the split and individual settle views |
| Computed endpoints return exactly what the UI needs | Their response shapes are not described by serializers, so there is no single schema to document or test against |
| Business rules for transactions live in one serializer | `TransactionSerializer.update` is ~240 lines. Its size hid an unreachable branch (finding F1) until `646b8bd` |

A natural next step, if the backend grows, would be splitting `accounts` into `accounts` (auth) and e.g. `ledger` (money), with an `urls.py` per app and the helpers moved into a `services.py`. That is a suggestion, not a description.

## Related chapters
- [04_BACKEND/04_FUNCTION_BASED_VIEWS.md](../04_BACKEND/04_FUNCTION_BASED_VIEWS.md)
- [04_BACKEND/10_BACKEND_FUNCTION_REFERENCE.md](../04_BACKEND/10_BACKEND_FUNCTION_REFERENCE.md)
- [08_ARCHITECTURAL_DECISIONS.md](08_ARCHITECTURAL_DECISIONS.md)
