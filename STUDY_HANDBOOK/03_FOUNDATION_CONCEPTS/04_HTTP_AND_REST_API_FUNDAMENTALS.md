# 04 — HTTP and REST API Fundamentals

> **Module:** 03 Foundation Concepts · **Read time:** 25 minutes · **Prerequisites:** none

The frontend and backend of SpendLog communicate only through HTTP. This chapter explains HTTP, JSON and REST using SpendLog's real requests.

---

## 1. An HTTP request, dissected

When you open a contact, the browser sends something like this (copied from the shape `lib/api.ts` produces):

```http
GET /contacts/4/balance/?settled=false HTTP/1.1
Host: <your-render-service>.onrender.com
Origin: https://spendlog-v2.vercel.app
Accept: application/json, text/plain, */*
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbl90eXBlIjoiYWNjZXNzIiwiZXhwIjo…
```

| Part | Value | Meaning |
|---|---|---|
| Method | `GET` | Read, do not change anything |
| Path | `/contacts/4/balance/` | Which resource |
| Query string | `?settled=false` | Options for this read |
| `Host` | the Render hostname | Which site; Django checks it against `ALLOWED_HOSTS` |
| `Origin` | the Vercel URL | Which web page made the request; used for CORS |
| `Authorization` | `Bearer <JWT>` | Who is asking |

And the response:

```http
HTTP/1.1 200 OK
Content-Type: application/json
Access-Control-Allow-Origin: https://spendlog-v2.vercel.app

{"contact_id":4,"contact_name":"alice","balance":20.0,"transactions":[…]}
```

## 2. Methods SpendLog uses

| Method | Meaning | Safe? (no changes) | SpendLog examples |
|---|---|---|---|
| GET | Read | Yes | `/transactions/`, `/profile/balance/` |
| POST | Create, or perform an action | No | `/transactions/` (create), `/login/`, `/contacts/4/settle-all/` (action) |
| PATCH | Update some fields | No | `/contacts/4/` (rename), `/transactions/12/` (edit) |
| DELETE | Remove | No | `/contacts/4/`, `/individual-transactions/9/` |
| OPTIONS | "What am I allowed to send?" — sent automatically by browsers as a CORS *preflight* | Yes | Any cross-origin request carrying an `Authorization` header or a JSON body — so almost every SpendLog call, GETs included. Browsers cache the answer for a while (django-cors-headers sends `Access-Control-Max-Age: 86400`; Chromium-based browsers cap it at 2 hours), so you will not see one before every request |
| PUT | Replace the whole resource | — | **Not used** — would return 405 |

## 3. Status codes

| Range | Meaning | SpendLog uses |
|---|---|---|
| 2xx success | It worked | 200, 201 Created, 204 No Content |
| 4xx client error | The request was wrong — fix the request | 400 validation, 401 not authenticated, 403 not your split, 404 not found / not yours, 405 wrong method |
| 5xx server error | The server failed | 500 on uncaught exceptions; 502/503 can come from Render itself when the service is down or starting |

> **Why it matters:** SpendLog's token-refresh logic depends on this split. A 4xx from `/refresh/` means "your session is over"; a 5xx or network error means "try again later" (commit `cd0a08b`).

## 4. JSON

JSON is text with six value types: object `{}`, array `[]`, string `""`, number, `true`/`false`, `null`. It has **no** decimal or date type — which is why SpendLog sends money as strings like `"150.00"` and dates as ISO strings like `"2026-11-01T14:00:00Z"`. See [02_SYSTEM_ARCHITECTURE/07_DATA_FLOW_ARCHITECTURE.md](../02_SYSTEM_ARCHITECTURE/07_DATA_FLOW_ARCHITECTURE.md) for how amounts change format on the way.

## 5. REST in SpendLog

REST is a convention: URLs name *things* (resources); methods say *what to do* with them.

| URL pattern | Resource | Collection or item |
|---|---|---|
| `/contacts/` | All my contacts | Collection: GET lists, POST creates |
| `/contacts/4/` | Contact 4 | Item: GET, PATCH, DELETE |
| `/transactions/`, `/transactions/12/` | Transactions | Same pattern |
| `/contacts/4/individual-transactions/` | Contact 4's lend/borrow entries | Nested collection |
| `/contacts/4/balance/`, `/profile/balance/` | Computed views of data | Read-only "report" resources |
| `/contacts/4/settle-all/`, `/transaction-splits/7/settle/` | Actions | "RPC-style" endpoints: POST performs a verb |

SpendLog is pragmatic: CRUD resources follow REST closely, while settlement uses action URLs. That is common and fine — `POST /transaction-splits/7/settle/` with `{"amount": 50}` is clearer than inventing a "settlement" resource.

All SpendLog paths end with `/`. Django's convention (`APPEND_SLASH`) redirects missing slashes for GET, but a POST to `/contacts` (no slash) cannot be redirected with its body and fails in development with an error. Always include the slash.

## 6. Statelessness

HTTP does not remember anything between requests. Each SpendLog request carries its own identity (the bearer token). The server keeps no record of "who is logged in" — apart from the refresh-token blacklist used for logout. This is why the backend can be restarted at any time without logging anyone out.

## 7. CORS in one paragraph

Browsers stop JavaScript on `https://spendlog-v2.vercel.app` from reading responses from a *different origin* (your Render URL) unless that server replies with `Access-Control-Allow-Origin` naming the page's origin. For non-simple requests (JSON body, `Authorization` header), the browser first sends an `OPTIONS` preflight. `django-cors-headers` answers both, using `CORS_ALLOWED_ORIGINS`. CORS protects users' browsers; it is **not** API security — curl and Postman ignore it. Details: [11_DEPLOYMENT_AND_PRODUCTION/07_CORS_ALLOWED_HOSTS_AND_CSRF.md](../11_DEPLOYMENT_AND_PRODUCTION/07_CORS_ALLOWED_HOSTS_AND_CSRF.md).

> **Try it:** open DevTools → Network on the deployed app, create a contact, and find both the `OPTIONS` and the `POST` request for `/contacts/`.

## Check yourself
1. Which SpendLog endpoints are not RESTful in the strict sense, and why is that acceptable?
2. What is the difference between 401 and 403 in SpendLog?
3. Why does money travel as a string?
4. Why does a POST from the frontend trigger two requests in the Network tab?

## Related chapters
- [02_SYSTEM_ARCHITECTURE/06_REQUEST_RESPONSE_LIFECYCLE.md](../02_SYSTEM_ARCHITECTURE/06_REQUEST_RESPONSE_LIFECYCLE.md)
- [14_APPENDICES/01_API_ENDPOINT_REFERENCE.md](../14_APPENDICES/01_API_ENDPOINT_REFERENCE.md)
