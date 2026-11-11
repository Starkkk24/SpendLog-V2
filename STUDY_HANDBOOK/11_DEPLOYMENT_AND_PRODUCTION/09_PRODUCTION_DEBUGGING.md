# 09 — Production Debugging

> **Module:** 11 Deployment & Production · A practical runbook. Tools: browser DevTools, Render logs, Vercel build logs, Supabase dashboard, Django admin.

---

## 1. First, locate the failing layer

```mermaid
flowchart TD
    A["Something is wrong in production"] --> B{"Does the page load at all?"}
    B -- "no" --> V["Vercel: deployment status, build logs"]
    B -- "offline page shown" --> N["Device offline, or Vercel unreachable"]
    B -- "yes" --> C{"DevTools → Network:<br/>API requests?"}
    C -- "none sent / 'blocked by CORS'" --> CO["CORS or NEXT_PUBLIC_API_URL"]
    C -- "status 0 / failed / very slow" --> R1["Render asleep, down, or deploying<br/>(check Render dashboard)"]
    C -- "400" --> R2["Host not allowed (HTML 'Bad Request')<br/>or validation error (JSON body)"]
    C -- "401 loop / bounced to /login" --> AU["Token / SECRET_KEY / clock issue"]
    C -- "404" --> NF["Wrong id or someone else's object<br/>(by design) or wrong URL"]
    C -- "500" --> L["Render logs: traceback"]
    C -- "200 but wrong data" --> D["Backend logic or stale cache<br/>(TanStack Devtools / refresh)"]
```

## 2. Where to look

| Source | Shows | Use for |
|---|---|---|
| DevTools → Network | Every request, status, headers, response body, timing | Almost everything |
| DevTools → Console | CORS errors; SpendLog's many `console.error(...)` calls | Frontend failures that show no UI |
| DevTools → Application | `localStorage` tokens, service worker status, caches, manifest | Auth and PWA problems |
| React Query Devtools | Cache keys, status, data | Stale/incorrect data (dev builds) |
| Render → Logs | Gunicorn access log, Django tracebacks (`DEBUG=False` still logs errors to stderr), the `print` in `individual_transaction_list` | 500s, startup crashes |
| Render → Events | Deploys, restarts, sleep/wake | "It stopped working at 3 pm" |
| Vercel → Deployments | Build logs, which commit is live | Build failures, env var at build time |
| Supabase → Dashboard | Database status, table data, logs | DB down/paused, data checks |
| Django admin `/admin/` | All rows across users | Verify what is really stored |

## 3. Common production failures and fixes

| Symptom | Cause | Fix |
|---|---|---|
| Backend crashes on boot: `ValueError: SECRET_KEY must be set` | Env var missing on Render | Set `SECRET_KEY` |
| Boot crash: `KeyError: 'DB_HOST'` | `USE_SUPABASE=True` but DB vars missing | Set all `DB_*` |
| Every request 400 "Bad Request" (HTML) | Host not in `ALLOWED_HOSTS` | Set `ALLOWED_HOSTS` or rely on `RENDER_EXTERNAL_HOSTNAME` |
| Console "No 'Access-Control-Allow-Origin' header" | Frontend origin not in `CORS_ALLOWED_ORIGINS`, **or** the backend crashed before CORS headers were added (e.g. a 500 from a proxy) | Check the origin string exactly; check Render logs |
| Login works, then everything 401s | `SECRET_KEY` changed between login and now (tokens invalid) | Log in again; keep the key stable |
| `relation "accounts_individualtransaction" does not exist` | Migrations not applied to Supabase | `migrate` against Supabase |
| Admin unstyled or 500 "Missing staticfiles manifest entry" | `collectstatic` not run | Add it to the build |
| Admin login: "CSRF verification failed" | HTTPS proxy / trusted origins | `CSRF_TRUSTED_ORIGINS`, `SECURE_PROXY_SSL_HEADER` |
| First request after a while takes very long | Service sleeping (plan-dependent, inferred) | Wait / upgrade / keep-alive |
| All requests fail with connection errors to the DB | Supabase paused or credentials rotated | Supabase dashboard; update `DB_PASSWORD` |
| Frontend calls `undefined/...` | `NEXT_PUBLIC_API_URL` missing at build | Set it in Vercel, redeploy |
| Users see an old UI | Service worker serving an older precache | Reload; check Application → Service Workers for a waiting worker |

## 4. Reproducing locally against production data — carefully

Running Django locally with `USE_SUPABASE=True` lets you debug with real data (this is the current local default). Treat it as **production access**: read-only investigation, no `migrate`, no test runs, no experiments. Prefer copying the data you need into a local SQLite database.

## 5. Making production easier to debug *(suggestions)*

| Addition | Benefit |
|---|---|
| Structured `LOGGING` config with request id | Correlate a user's report with log lines |
| Replace `console.error` with toasts + an error reporter | Users see failures; you get stack traces |
| `/health/` endpoint that touches the database | Monitoring and keep-alive |
| `Server-Timing` header from a timing middleware | Server vs network time in DevTools |

## Related chapters
- [12_TESTING_AND_DEBUGGING/06_COMMON_ERRORS_AND_SOLUTIONS.md](../12_TESTING_AND_DEBUGGING/06_COMMON_ERRORS_AND_SOLUTIONS.md)
- [12_TESTING_AND_DEBUGGING/05_DEBUGGING_REQUEST_FLOWS.md](../12_TESTING_AND_DEBUGGING/05_DEBUGGING_REQUEST_FLOWS.md)
