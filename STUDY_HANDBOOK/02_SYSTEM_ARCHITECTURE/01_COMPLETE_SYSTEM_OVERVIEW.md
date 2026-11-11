# 01 — Complete System Overview

> **Module:** 02 System Architecture · **Read time:** 20 minutes · **Prerequisites:** [00_START_HERE/01_PROJECT_OVERVIEW.md](../00_START_HERE/01_PROJECT_OVERVIEW.md)

This chapter gives the whole system on one page: a mind map of every part, the runtime architecture, and an index of where every other architecture diagram lives.

---

## 1. Mind map of the whole project

```mermaid
mindmap
  root((SpendLog))
    Frontend · Next.js 16
      App Router
        "(auth): login, signup"
        "(main): contacts, transactions, profile"
        offline page
        legacy: dashboard, transactions/new, edit
      Components
        ui primitives (16)
        navigation (BottomNav, PageHeader, FetchProgress)
        feature (Create/Edit modals, ShareStatementSheet, ContactBalanceList)
      Data layer
        services (auth, contacts, transactions, balance)
        lib/api.ts Axios + interceptors
        TanStack Query cache
      PWA
        manifest.ts
        sw.ts → public/sw.js (Serwist)
    Backend · Django 6 + DRF
      Project package "backend/backend"
        settings.py
        urls.py (20 routes, flat)
        wsgi.py / asgi.py
      App "accounts"
        models (Contact, Transaction, TransactionSplit, IndividualTransaction)
        serializers (Signup, Contact, Split, Transaction, Individual)
        views (3 APIViews + 15 function views + 4 helpers)
        admin
        tests (36)
      Auth
        SimpleJWT access 10 min / refresh 7 days
        token_blacklist
    Database
      SQLite locally
      PostgreSQL on Supabase (USE_SUPABASE)
      7 migrations
    Deployment
      Vercel · frontend
      Render · Gunicorn + WhiteNoise
      Supabase · Postgres
```

**What to notice:** the backend is one Django app (`accounts`) holding both authentication and all money logic. The frontend has a clear three-step data path (component → service → Axios). The two sides share nothing except the HTTP contract.

## 2. Runtime architecture

```mermaid
flowchart TB
    subgraph Client["Browser / installed PWA"]
        direction TB
        Pages["Pages (client components)<br/>app/(main)/*, app/(auth)/*"]
        Feature["Feature components<br/>CreateTransactionModal, EditTransactionModal,<br/>ShareStatementSheet, ContactBalanceList"]
        UIKit["UI primitives<br/>Button, Sheet, Dialog, Toast, AmountKeypad …"]
        RQ["TanStack Query<br/>QueryClient cache"]
        Services["services/*.ts"]
        Axios["lib/api.ts<br/>Axios instance"]
        Store[("localStorage<br/>access, refresh")]
        SW["Service worker<br/>precache + /offline fallback"]
        Pages --> Feature --> UIKit
        Pages <--> RQ
        Feature <--> RQ
        RQ --> Services
        Feature --> Services
        Services --> Axios
        Axios <--> Store
    end

    subgraph Backend["Django on Render"]
        direction TB
        WSGI["Gunicorn → backend.wsgi.application"]
        MW["Middleware chain<br/>CORS → Security → WhiteNoise → … → Auth"]
        URLS["backend/urls.py"]
        Views["accounts/views.py"]
        Auth["JWTAuthentication + IsAuthenticated"]
        Ser["accounts/serializers.py"]
        Models["accounts/models.py (ORM)"]
        WSGI --> MW --> URLS --> Views
        Views --> Auth
        Views --> Ser --> Models
        Views --> Models
    end

    DB[("PostgreSQL (Supabase)<br/>or SQLite locally")]

    Axios -- "HTTPS + JSON<br/>Authorization: Bearer" --> WSGI
    Models -- "SQL" --> DB
```

**What to notice:**
1. **Two kinds of state live in the browser.** UI state (which sheet is open, what is typed) lives in React `useState`. Server data (contacts, balances) lives in the TanStack Query cache. Tokens live in `localStorage`. Nothing else persists.
2. **Feature components sometimes call services directly** (the modals call `createTransaction`, `updateTransaction`, `createContact`) and then tell the cache to refresh. Reads usually go through `useQuery`.
3. **Every request passes the same backend checkpoints**: middleware → URL match → authentication → permission → view logic → ORM. Security is enforced in the bottom half of this picture, never the top.

## 3. Layer responsibilities

| Layer | Responsible for | Not responsible for |
|---|---|---|
| Pages | Layout of one screen; local UI state; choosing which data to request | Building URLs or headers |
| Feature components | Complex forms and sheets (create/edit transaction, share statement) | Authorization decisions |
| UI primitives | Look and behaviour (animation, focus, scroll lock) | Data |
| TanStack Query | Caching, loading/error flags, refetch, invalidation | Sending requests itself (it calls your service functions) |
| Services | One function per endpoint; request shape; returning `response.data` | Error presentation |
| `lib/api.ts` | Base URL, token header, refresh-and-retry, redirect on session end | Business logic |
| Middleware | CORS headers, security headers, static files, sessions for admin | API authentication (done by DRF) |
| URLs | Mapping paths to views | Anything else |
| Views | Authentication/permission declaration, ownership scoping, orchestration, HTTP status codes | Field-level validation of transactions (delegated to serializers) |
| Serializers | Validation rules, JSON shape, creating/updating rows | Choosing which rows a user may see (views do that) |
| Models | Table structure, relationships, constraints | Business rules (mostly in serializers and views) |
| Database | Storage, uniqueness, foreign-key integrity | "Exactly one payer" (not a DB constraint) |

## 4. Index of architecture diagrams

| # | Diagram | Where |
|---|---|---|
| 1 | Project mind map | This chapter, §1 |
| 2 | Full repository file tree | [02_COMPLETE_REPOSITORY_FILE_TREE.md](02_COMPLETE_REPOSITORY_FILE_TREE.md) |
| 3 | Frontend architecture | [03_FRONTEND_ARCHITECTURE.md](03_FRONTEND_ARCHITECTURE.md) |
| 4 | Backend architecture | [04_BACKEND_ARCHITECTURE.md](04_BACKEND_ARCHITECTURE.md) |
| 5 | Frontend ↔ backend connection map | [05_FRONTEND_BACKEND_CONNECTION.md](05_FRONTEND_BACKEND_CONNECTION.md) |
| 6 | Request-response lifecycle | [06_REQUEST_RESPONSE_LIFECYCLE.md](06_REQUEST_RESPONSE_LIFECYCLE.md) |
| 7 | Database ER diagram | [07_DATABASE/02_SPENDLOG_ER_DIAGRAM.md](../07_DATABASE/02_SPENDLOG_ER_DIAGRAM.md) |
| 8 | Authentication lifecycle | [05_AUTHENTICATION_AND_SECURITY/05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md](../05_AUTHENTICATION_AND_SECURITY/05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md) |
| 9 | Authorization and ownership flow | [05_AUTHENTICATION_AND_SECURITY/08_USER_OWNERSHIP_AND_DATA_ISOLATION.md](../05_AUTHENTICATION_AND_SECURITY/08_USER_OWNERSHIP_AND_DATA_ISOLATION.md) |
| 10 | Feature-level data flow and cache invalidation | [07_DATA_FLOW_ARCHITECTURE.md](07_DATA_FLOW_ARCHITECTURE.md) and each [feature walkthrough](../09_FEATURE_WALKTHROUGHS/README.md) |
| 11 | PWA lifecycle | [08_PWA/03_CACHING_OFFLINE_AND_UPDATES.md](../08_PWA/03_CACHING_OFFLINE_AND_UPDATES.md) |
| 12 | Deployment architecture | [11_DEPLOYMENT_AND_PRODUCTION/01_DEPLOYMENT_ARCHITECTURE.md](../11_DEPLOYMENT_AND_PRODUCTION/01_DEPLOYMENT_ARCHITECTURE.md) |

## 5. What would break if each layer disappeared

| Remove… | Result |
|---|---|
| `lib/api.ts` request interceptor | Every protected call returns 401; the app bounces to `/login` |
| `lib/api.ts` response interceptor | Users are effectively logged out every 10 minutes (access token lifetime) |
| `QueryClientProvider` in `providers.tsx` | Every `useQuery` throws "No QueryClient set" and pages crash |
| `JWTAuthentication` in `REST_FRAMEWORK` | `request.user` is always anonymous; every protected view returns 401 |
| `@permission_classes([IsAuthenticated])` on a view | Anonymous requests reach the view; filtering by an `AnonymousUser` would fail or leak (see [05_AUTHENTICATION_AND_SECURITY/06_BACKEND_API_PROTECTION.md](../05_AUTHENTICATION_AND_SECURITY/06_BACKEND_API_PROTECTION.md)) |
| `transaction.atomic()` in `TransactionSerializer.create` | A failure while inserting splits could leave a transaction with no or partial splits |
| `CorsMiddleware` | The deployed frontend cannot read any API response (browser blocks it) |
| `select_related`/`prefetch_related` in `get_user_transactions` | Transaction list goes from 4 queries to `4N + 2` |

## Related chapters
- [06_REQUEST_RESPONSE_LIFECYCLE.md](06_REQUEST_RESPONSE_LIFECYCLE.md) — the same picture in motion
- [08_ARCHITECTURAL_DECISIONS.md](08_ARCHITECTURAL_DECISIONS.md) — why it is shaped this way
