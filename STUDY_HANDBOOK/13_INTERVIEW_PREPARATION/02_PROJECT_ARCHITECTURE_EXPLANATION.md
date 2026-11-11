# 02 — Explaining the Architecture (whiteboard version)

> **Module:** 13 Interview Preparation · Draw this, then talk through one request.

---

## 1. The drawing

```mermaid
flowchart LR
    B["Browser / PWA<br/>Next.js client components"] -->|"1 · HTML/JS"| V["Vercel"]
    B -->|"2 · JSON + Bearer JWT"| R["Render: Gunicorn → Django + DRF"]
    R -->|"3 · SQL over TLS"| S[("Supabase PostgreSQL")]
    subgraph Browser internals
        UI["Pages"] --> Q["TanStack Query cache"] --> SV["services/*.ts"] --> AX["Axios + interceptors"]
    end
    subgraph Django internals
        MW["Middleware (CORS…)"] --> U["urls.py"] --> VW["views (auth + ownership)"] --> SZ["serializers (rules)"] --> M["models / ORM"]
    end
```

## 2. Talk track (≈ 3 minutes)

1. **Split responsibilities.** "The frontend only renders and caches; all rules and all security are in the API. The two talk over JSON, so either side can change independently — the price is CORS configuration and no shared types."
2. **Frontend data path.** "A page calls `useQuery` with a key like `['transaction', 12]`. The query function calls a service, which uses one Axios instance. A request interceptor adds the bearer token; a response interceptor catches 401s, refreshes the token once — shared across parallel requests — and replays the request. Writes call a service and then invalidate key prefixes, so every screen showing that data refetches."
3. **Backend path.** "Django middleware handles CORS and host checks. The URL resolves to a DRF view. `JWTAuthentication` identifies the user, `IsAuthenticated` requires one, and the view's query is scoped to that user — so another user's id is simply not found. Serializers enforce the business rules and do the atomic writes."
4. **Data.** "One owner column — contacts. Transactions belong to the user through their payer; splits through their transaction. Each split has an amount and a settled amount; balances are computed on read."
5. **Deployment.** "Vercel builds the frontend with the API URL inlined; Render runs Gunicorn with WhiteNoise for static files; Supabase's pooler on port 6543 with SSL. Settings come from environment variables and the app refuses to start without a secret key."

## 3. Questions this invites — and short answers

| Question | Answer |
|---|---|
| "Why not server-side rendering?" | Tokens are in `localStorage`, which only the browser can read; all data fetching is client-side. It keeps private data off the frontend server. Trade-off: skeletons on first load. |
| "Where would you put a new business rule?" | Serializer `validate()` for input rules; the view's query for visibility rules; a database constraint as a backstop. |
| "How do the two halves stay in sync?" | They do not share code — the contract is the JSON shape. I'd add shared types generated from an OpenAPI schema (e.g. drf-spectacular). |
| "What's the single biggest scaling risk?" | Lists and balances return and compute over all rows — pagination and SQL aggregation are the next steps. |

## Related chapters
- [02_SYSTEM_ARCHITECTURE/01_COMPLETE_SYSTEM_OVERVIEW.md](../02_SYSTEM_ARCHITECTURE/01_COMPLETE_SYSTEM_OVERVIEW.md)
- [02_SYSTEM_ARCHITECTURE/08_ARCHITECTURAL_DECISIONS.md](../02_SYSTEM_ARCHITECTURE/08_ARCHITECTURAL_DECISIONS.md)
