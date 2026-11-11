# 05 — Debugging Request Flows

> **Module:** 12 Testing & Debugging · Method: follow the request through the same layers as [02_SYSTEM_ARCHITECTURE/06_REQUEST_RESPONSE_LIFECYCLE.md](../02_SYSTEM_ARCHITECTURE/06_REQUEST_RESPONSE_LIFECYCLE.md), checking each boundary.

---

## 1. The boundary checklist

| # | Boundary | Question | How to check |
|---|---|---|---|
| 1 | Component → service | Was the handler called with the right values? | `console.log` in the handler; React DevTools for state |
| 2 | Service → Axios | Right URL, method, body? | DevTools → Network → request **Payload** |
| 3 | Axios → network | `Authorization` header present? | Network → request **Headers** |
| 4 | Browser → Django | Did it arrive? Preflight OK? | Network shows the `OPTIONS`; `runserver` console prints each request |
| 5 | Django → view | Right URL pattern? | 404 with Django's debug page (local, `DEBUG=True`) lists the patterns tried |
| 6 | Auth/permission | 401/403? | Response body `detail` / `error` |
| 7 | Serializer | 400 body | Field-level messages |
| 8 | ORM | Right rows? | Django shell; admin; `print(queryset.query)` |
| 9 | Response → service | Shape as expected? | Network → **Response**; remember numbers vs strings (F17) |
| 10 | Service → cache → UI | Cache updated? | React Query Devtools; did you invalidate the right key? |

## 2. Worked example: "I settled ₹50 but the contact's balance did not change"

1. **Network tab:** `POST /transaction-splits/7/settle/` → 200 with `settled_amount: "…"`. So the backend accepted it.
2. **Was the balance refetched?** Look for `GET /contacts/4/balance/` *after* the POST. If missing, the invalidation did not match the key.
3. **Which page did the settle?** The detail page invalidates `["contactBalance"]` (all contacts) — fine. A custom new page that invalidated `["contactBalance", 4, false]` only would miss the Settled tab's key.
4. **If the GET happened but shows the old value:** check the backend — run the same request with curl; inspect the split in `/admin/`.
5. **If curl is right but the UI is not:** a stale `useRetained` value or a local state copy (the modals copy query data into local state).

## 3. Backend debugging tools

| Tool | Use |
|---|---|
| `runserver` console | Every request line with status; tracebacks with `DEBUG=True` |
| `breakpoint()` in a view | Drops into `pdb` in the `runserver` terminal — inspect `request.data`, `request.user`, querysets |
| `python manage.py shell` | Run ORM queries by hand: `from accounts.views import contact_ledger` … |
| Django debug page | With `DEBUG=True`, a 500 shows the traceback, local variables and settings |
| `print(qs.query)` | See the SQL a QuerySet will run |
| DRF browsable API | Open `/contacts/` in a browser — only works with session auth, so in SpendLog it mainly shows 401 messages |

## 4. Frontend debugging tools

| Tool | Use |
|---|---|
| Network tab | The truth about every request |
| Console | SpendLog logs most failures with `console.error("Failed to …", error)` — read them first |
| Application → Local Storage | Inspect or delete `access` / `refresh` to simulate expiry or logout |
| Application → Service Workers | "Update on reload" / "Bypass for network" when the SW confuses you |
| React Query Devtools | Keys, status, data, manual invalidate |
| React DevTools | Component props and state |

## 5. Simulating situations

| To simulate | Do |
|---|---|
| Expired access token | Edit `localStorage.access` to garbage → next request 401 → refresh flow |
| Expired session | Delete `localStorage.refresh` and corrupt `access` → redirect to `/login` |
| Offline | Network → "Offline" |
| Slow backend | Network → throttling "Slow 4G" |
| Another user | Second browser profile / private window |

## Related chapters
- [06_COMMON_ERRORS_AND_SOLUTIONS.md](06_COMMON_ERRORS_AND_SOLUTIONS.md)
- [11_DEPLOYMENT_AND_PRODUCTION/09_PRODUCTION_DEBUGGING.md](../11_DEPLOYMENT_AND_PRODUCTION/09_PRODUCTION_DEBUGGING.md)
