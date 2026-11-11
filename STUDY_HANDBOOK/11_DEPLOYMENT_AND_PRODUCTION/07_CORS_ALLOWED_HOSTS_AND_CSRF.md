# 07 — CORS, ALLOWED_HOSTS and CSRF

> **Module:** 11 Deployment & Production · **Source:** [settings.py:36-44, 74-91](../../backend/backend/settings.py#L36-L91), [next.config.ts](../../frontend/next.config.ts)

Three settings that are often confused. They protect different things.

---

## 1. At a glance

| | CORS | `ALLOWED_HOSTS` | CSRF |
|---|---|---|---|
| Protects | **Users' browsers** from scripts on other sites reading your API's responses | **Your server** from requests with a forged `Host` header (host-header attacks, cache poisoning) | **Logged-in users** from other sites submitting forms with their cookies |
| Checked by | The browser, using headers the server sends | Django (`request.get_host()`) | Django `CsrfViewMiddleware` |
| SpendLog setting | `CORS_ALLOWED_ORIGINS` | `ALLOWED_HOSTS` (+ `RENDER_EXTERNAL_HOSTNAME`) | Defaults; relevant only to the admin |
| Failure looks like | Console: "blocked by CORS policy"; Axios: network error without `response` | HTTP 400 "Bad Request" | 403 "CSRF verification failed" |

## 2. CORS in SpendLog

```python
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://10.92.215.10:3000",
    "https://spendlog-v2.vercel.app",
]
```

How a request from the deployed site is handled:

```mermaid
sequenceDiagram
    participant B as Browser on spendlog-v2.vercel.app
    participant R as Django on Render (CorsMiddleware)
    B->>R: OPTIONS /contacts/  (Origin, Access-Control-Request-Method: POST, …-Headers: authorization, content-type)
    R-->>B: 200 Access-Control-Allow-Origin: https://spendlog-v2.vercel.app<br/>Allow-Headers: authorization, content-type, … · Max-Age: 86400
    B->>R: POST /contacts/  Authorization: Bearer … (Origin: https://spendlog-v2.vercel.app)
    R-->>B: 201 + Access-Control-Allow-Origin
    Note over B: Browser lets JavaScript read the response
```

| Point | Detail |
|---|---|
| Exact match | Scheme + host + port. `https://spendlog-v2.vercel.app/` (trailing slash) would not match |
| History | `CORS_ALLOW_ALL_ORIGINS = True` until `9f02786` (2026-10-17); the Vercel URL added in `691ff5c` the same night |
| Not a security boundary for the API | curl/Postman/scripts ignore CORS. The JWT is what protects the data |
| No credentials | `CORS_ALLOW_CREDENTIALS` is not needed — tokens are headers, not cookies |

**Frontend dev counterpart:** `allowedDevOrigins` in `next.config.ts` lists the LAN IPs from which the Next.js **dev server** accepts requests for its own assets (needed when testing on a phone over Wi-Fi).

## 3. `ALLOWED_HOSTS`

Django rejects requests whose `Host` header is not listed (400). In SpendLog:

| Source | Hosts |
|---|---|
| Env var `ALLOWED_HOSTS` (if set) | Whatever you list |
| Default (if unset) | `localhost`, three LAN IPs, `127.0.0.1`, and an empty string (from the trailing comma) |
| `RENDER_EXTERNAL_HOSTNAME` | Appended automatically on Render |

When `DEBUG=True` and the list is empty, Django allows `localhost` variants anyway; SpendLog's list is never empty, so the defaults above apply.

## 4. CSRF — why the API does not need it

A CSRF attack works because browsers attach **cookies** to cross-site requests automatically. SpendLog's API authenticates with an `Authorization` header, which another site's page cannot add to a user's request. DRF's `APIView` exempts views from Django's CSRF middleware and only re-applies CSRF inside `SessionAuthentication` — which is not configured. So:

| Area | CSRF status |
|---|---|
| API endpoints | Not applicable (no cookie auth) |
| Django admin (`/admin/`) | Protected by `CsrfViewMiddleware` (session cookies) |

> **Watch out:** if the admin login on Render fails with "CSRF verification failed… Origin checking failed", add the Render URL to `CSRF_TRUSTED_ORIGINS` (e.g. `["https://<service>.onrender.com"]`) and consider `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")` so Django knows the original request was HTTPS.

## 5. Scenario table

| Scenario | What to change |
|---|---|
| New custom frontend domain | Add it to `CORS_ALLOWED_ORIGINS`, redeploy backend |
| Vercel preview builds must call the API | `CORS_ALLOWED_ORIGIN_REGEXES` for your project's preview pattern (or a staging API) |
| New backend domain | `ALLOWED_HOSTS` (env var) + frontend `NEXT_PUBLIC_API_URL` + redeploy frontend |
| Phone testing on a new LAN IP | Add `http://<ip>:3000` to CORS, `<ip>` to `ALLOWED_HOSTS` (env or default) and `allowedDevOrigins` |

## Related chapters
- [03_FOUNDATION_CONCEPTS/04_HTTP_AND_REST_API_FUNDAMENTALS.md §7](../03_FOUNDATION_CONCEPTS/04_HTTP_AND_REST_API_FUNDAMENTALS.md)
- [09_PRODUCTION_DEBUGGING.md](09_PRODUCTION_DEBUGGING.md)
