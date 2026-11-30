# 06 — Request-Response Lifecycle

> **Module:** 02 System Architecture · **Read time:** 25 minutes · **Prerequisites:** [04_HTTP_AND_REST_API_FUNDAMENTALS.md](../03_FOUNDATION_CONCEPTS/04_HTTP_AND_REST_API_FUNDAMENTALS.md)

If you only re-read one architecture chapter after time away, make it this one. It follows two real requests through every layer.

---

## 1. Lifecycle A — opening a transaction (authenticated GET)

The user taps a row on `/transactions`, which navigates to `/transactions/12`.

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant Page as TransactionDetailPage
    participant RQ as TanStack Query
    participant Svc as services/transactions.ts
    participant AX as lib/api.ts (Axios)
    participant LS as localStorage
    participant MW as Django middleware
    participant URL as urls.py
    participant V as transaction_detail
    participant JWT as JWTAuthentication
    participant ORM as ORM / DB
    participant S as TransactionSerializer

    U->>Page: tap row → router.push("/transactions/12")
    Page->>RQ: useQuery(["transaction", 12])
    alt cached and fresh (< 2 min)
        RQ-->>Page: data (no request)
    else missing or stale
        RQ->>Svc: getTransaction(12)
        Svc->>AX: api.get("/transactions/12/")
        AX->>LS: getItem("access")
        AX->>MW: GET /transactions/12/<br/>Authorization: Bearer eyJ…
        MW->>URL: CORS ok, host ok
        URL->>V: transaction_detail(request, pk=12)
        V->>JWT: (DRF) authenticate header
        JWT-->>V: request.user = User(id=1)
        V->>V: IsAuthenticated ✔
        V->>ORM: get_object_or_404(get_user_transactions(user), id=12)
        ORM-->>V: Transaction + payer (JOIN) + splits + split users + split contacts (4 queries)
        V->>S: TransactionSerializer(transaction_obj).data
        S-->>V: dict with names, remaining_amount, splits[]
        V-->>MW: Response(dict) → JSON, 200
        MW-->>AX: + Access-Control-Allow-Origin
        AX-->>Svc: response
        Svc-->>RQ: response.data
        RQ-->>Page: data, isPending=false
    end
    Page-->>U: render summary + splits
```

### Step by step

| # | Layer | What happens | File |
|---|---|---|---|
| 1–2 | Page | `useQuery` looks up key `["transaction", 12]`. `enabled` is true because `12` is a positive integer. | [transactions/[id]/page.tsx:93-104](../../frontend/app/%28main%29/transactions/[id]/page.tsx#L93-L104) |
| 3 | Cache | If an entry exists and is younger than `staleTime` (2 min), it is returned and **no request is made**. If it exists but is stale, it is returned *and* a background refetch starts. | [providers.tsx:14-26](../../frontend/app/providers.tsx#L14-L26) |
| 4–5 | Service | `getTransaction` is one line: `api.get(`/transactions/${id}/`)` then `return response.data`. | [services/transactions.ts:48-51](../../frontend/services/transactions.ts#L48-L51) |
| 6–7 | Axios request interceptor | Reads `access` from `localStorage` and sets the `Authorization` header. | [lib/api.ts:11-21](../../frontend/lib/api.ts#L11-L21) |
| 8 | Middleware | `CorsMiddleware` recognises the origin; `CommonMiddleware` validates the `Host` header against `ALLOWED_HOSTS`. | [settings.py:74-91](../../backend/backend/settings.py#L74-L91) |
| 9 | URL | `path("transactions/<int:pk>/", transaction_detail)` matches; `"12"` is converted to the integer `12` and passed as `pk`. | [urls.py:34](../../backend/backend/urls.py#L34) |
| 10–11 | Authentication | DRF calls `JWTAuthentication`: split the header, verify the signature with `SECRET_KEY`, check `exp`, load the user by the `user_id` claim. | settings `REST_FRAMEWORK` |
| 12 | Permission | `IsAuthenticated` passes because `request.user` is a real user. | [views.py:198-200](../../backend/accounts/views.py#L198-L200) |
| 13–14 | ORM | The transaction is looked up **inside the user's own transactions**, so another user's id gives 404, not someone else's data. | [views.py:202-205](../../backend/accounts/views.py#L202-L205) |
| 15–16 | Serializer | Converts the model and its prefetched splits into plain Python types; adds computed fields. | [serializers.py:81-116](../../backend/accounts/serializers.py#L81-L116) |
| 17 | Response | DRF's JSON renderer encodes it. Model `DecimalField`s become **strings** (`"150.00"`), computed `Decimal`s (like `remaining_amount`) become **numbers** (`10.0`), datetimes become ISO strings. See [07_DATA_FLOW_ARCHITECTURE.md §1](07_DATA_FLOW_ARCHITECTURE.md#1-one-amounts-journey-450-split-three-ways). | — |
| 18–20 | Back up | Axios resolves; the service returns `response.data`; TanStack stores it under the key and re-renders the page. | — |

### The 4 SQL queries (captured during the audit, SQLite)

```sql
-- 1. transaction + payer user + payer contact in one JOIN (select_related)
SELECT accounts_transaction.*, auth_user.*, accounts_contact.* FROM accounts_transaction
  LEFT OUTER JOIN auth_user ON payer_user_id = auth_user.id
  LEFT OUTER JOIN accounts_contact ON payer_contact_id = accounts_contact.id
  WHERE (payer_user_id = 1 OR accounts_contact.owner_id = 1) AND id = 12;
-- 2. all splits for the transaction(s)               (prefetch_related "splits")
SELECT … FROM accounts_transactionsplit WHERE transaction_id IN (12);
-- 3. users referenced by those splits                (prefetch "splits__user")
SELECT … FROM auth_user WHERE id IN (1);
-- 4. contacts referenced by those splits             (prefetch "splits__contact")
SELECT … FROM accounts_contact WHERE id IN (4, 7);
```

(Column lists shortened; the detail query adds `AND id = 12` to the list query shown in [10_OPTIMIZATION_AND_PERFORMANCE/04_QUERY_OPTIMIZATION_IN_SPENDLOG.md](../10_OPTIMIZATION_AND_PERFORMANCE/04_QUERY_OPTIMIZATION_IN_SPENDLOG.md).)

## 2. Lifecycle B — creating a transaction (POST with validation)

```mermaid
sequenceDiagram
    autonumber
    participant M as CreateTransactionModal
    participant Svc as createTransaction()
    participant AX as Axios
    participant V as transaction_list (POST)
    participant S as TransactionSerializer
    participant DB as Database
    participant RQ as TanStack Query

    M->>M: client checks: date/time, total > 0, ≥1 participant,<br/>valid expressions, amounts sum to total
    M->>Svc: payload {payer_user, payer_contact, total_amount, note,<br/>transaction_datetime (ISO), splits[]}
    Svc->>AX: api.post("/transactions/", payload)
    AX->>V: POST + Bearer token
    V->>S: TransactionSerializer(data=…, context={"request": request})
    V->>S: is_valid()
    S->>S: field validation (PK lookups for user/contact ids)
    S->>S: validate(): exactly one payer, ownership,<br/>one participant per split, no duplicates,<br/>payer in splits, sum == total
    alt invalid
        S-->>V: errors
        V-->>AX: 400 {"splits": ["…"]}
        AX-->>M: throws AxiosError → console.error
    else valid
        V->>S: save() → create(validated_data)
        S->>DB: BEGIN
        S->>DB: INSERT transaction
        S->>DB: INSERT splits (bulk_create; payer's split pre-settled)
        S->>DB: COMMIT
        V->>DB: re-fetch with get_user_transactions(...).get(id=…)
        V-->>AX: 201 + full serialized transaction
        AX-->>Svc: response.data
        Svc-->>M: resolved
        M->>RQ: onCreated(): invalidate ["transactions"], ["profileBalance"], ["contactBalance"] (not awaited)
        M->>M: onClose()
        RQ->>RQ: refetch active queries in background
    end
```

### What to notice

1. **Validation happens twice, for different reasons.** The modal checks the sums so the user gets instant feedback. The serializer checks everything again because the backend can never trust a client. See [04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md](../04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md).
2. **`context={"request": request}`** is how the serializer knows who `request.user` is, so it can reject other people's contacts.
3. **The write is atomic.** Either the transaction *and* all its splits are stored, or nothing is.
4. **The response is re-fetched** through the optimized queryset so its shape is identical to `GET` and costs a constant number of queries.
5. **Cache refresh is fire-and-forget.** The transactions page passes an `onCreated` that does `void Promise.all([...invalidate...])`, so the modal closes as soon as the POST succeeds.

## 3. Lifecycle C — the same GET with an expired access token

```mermaid
sequenceDiagram
    autonumber
    participant AX as Axios response interceptor
    participant API as Django
    participant LS as localStorage

    AX->>API: GET /transactions/ (expired access)
    API-->>AX: 401 token_not_valid
    AX->>AX: status 401, not retried, not /refresh/ → continue
    AX->>LS: getItem("refresh")
    alt no refresh token
        AX->>LS: remove both tokens
        AX->>AX: window.location.href = "/login"
    else refresh token present
        AX->>API: POST /refresh/ {refresh} (plain axios, shared refreshPromise)
        alt 200
            API-->>AX: {access}
            AX->>LS: setItem("access", new)
            AX->>API: retry GET /transactions/ with new token (_retry = true)
            API-->>AX: 200
        else 4xx (expired/blacklisted)
            AX->>LS: remove both tokens
            AX->>AX: redirect to /login
        else 5xx / network
            AX-->>AX: reject, keep tokens (user can retry)
        end
    end
```

Full explanation: [05_AUTHENTICATION_AND_SECURITY/05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md](../05_AUTHENTICATION_AND_SECURITY/05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md).

## 4. Status codes you will meet, and who produces them

| Code | Produced by | When in SpendLog |
|---|---|---|
| 200 OK | Views | Successful GET/PATCH/action |
| 201 Created | Views | Signup, contact/transaction/individual create |
| 204 No Content | Views | Successful DELETE |
| 400 Bad Request | Serializer errors, manual checks, Django host validation | Invalid input; nothing to settle; delete blocked; bad statement params; host not allowed |
| 401 Unauthorized | `JWTAuthentication` / `IsAuthenticated`; `LoginAPI` | Missing/invalid/expired token; wrong password |
| 403 Forbidden | Manual check | Settling/unsettling a split you are not a party to |
| 404 Not Found | `get_object_or_404`, manual `DoesNotExist` handling, URL resolver | Unknown id **or someone else's** id |
| 405 Method Not Allowed | `@api_view` / `APIView` | e.g. `PUT /contacts/1/` (only GET, PATCH, DELETE allowed) |
| 500 Server Error | Uncaught exception | See finding F2 (duplicate contact name). F3 (protected delete) and F4 (bad decimal) were fixed in `646b8bd` |

## Related chapters
- [07_DATA_FLOW_ARCHITECTURE.md](07_DATA_FLOW_ARCHITECTURE.md) — how the data changes shape along the way
- [12_TESTING_AND_DEBUGGING/05_DEBUGGING_REQUEST_FLOWS.md](../12_TESTING_AND_DEBUGGING/05_DEBUGGING_REQUEST_FLOWS.md) — following a real request in DevTools and logs
