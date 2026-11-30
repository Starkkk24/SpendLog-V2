# Phase 6 — Sharing, Settle-All and Session Hardening (2026-11-01 → 2026-11-02)

> **Module:** 01 Project Evolution · **Commits:** 9 (`7b2683b` … `8e648b9`) · **Status of facts:** Verified (git)

The latest phase, ending at the audited commit. It adds the features that make SpendLog useful *between* people (statements you can send) and fixes how sessions behave on an unreliable network.

## 1. What was built

| Date | Commit | What changed |
|---|---|---|
| 11-01 | `7b2683b` | **UI redesign**, new logo, **WhatsApp statement sharing** (`statement_view`, `ShareStatementSheet`, `lib/statement.ts`), the **timezone fix** (`lib/datetime.ts`), the `contact_ledger()`/`ledger_balance()` helpers, +81 test lines |
| 11-01 | `c2a3996` | Search on the transactions page |
| 11-01 | `c015e19` | **Settle net balance** (`settle_contact_view`, `/contacts/<pk>/settle-all/`), +53 test lines |
| 11-01 | `4ae7ec9` | Search on the contact page |
| 11-01 | `dc6bb94` | Statement text formatted as a monospace table |
| 11-01 | `67599a7` | **Keep the session on transient refresh failures** |
| 11-02 | `cd0a08b` | **Logout works when the API is unreachable**; any 4xx refresh ends the session |
| 11-02 | `2919a9e` | **Statement as a PNG image** (`lib/statementImage.ts`, Web Share API) |
| 11-02 | `8e648b9` | **Pending settlements by contact** on the profile page (`ContactBalanceList`), +85 test lines |

## 2. Refactoring that made new features cheap

Before `7b2683b`, `balance_view` built its rows inline. The commit extracted two helpers:

- `contact_ledger(user, contact)` — every expense split and individual transaction with a contact, as uniform dictionaries, newest first.
- `ledger_balance(rows)` — the net of the unsettled parts.

Three views now reuse them: `balance_view`, `statement_view` and `settle_contact_view`. That is why settle-all (`c015e19`) needed only about 50 lines of backend code. This is a good example of "make the change easy, then make the easy change". See [04_BACKEND/10_BACKEND_FUNCTION_REFERENCE.md](../04_BACKEND/10_BACKEND_FUNCTION_REFERENCE.md).

## 3. The timezone fix

A `<input type="datetime-local">` produces text like `2026-11-01T19:30` with **no timezone**. Django (with `USE_TZ = True`, `TIME_ZONE = 'UTC'`) treated that as 19:30 **UTC** — 5½ hours off for a user in India. The fix converts the local time to an absolute ISO timestamp in the browser before sending:

```ts
// frontend/lib/datetime.ts (current file)
export function toApiDateTime(local: string) {
    const date = new Date(local);
    return Number.isNaN(date.getTime()) ? local : date.toISOString();
}
```

`new Date("2026-11-01T19:30")` is interpreted in the device's local zone; `.toISOString()` turns it into `2026-11-01T14:00:00.000Z`. Study: [06_FRONTEND/07_FORMS_AND_VALIDATION.md](../06_FRONTEND/07_FORMS_AND_VALIDATION.md).

## 4. Session hardening

Two small commits changed the refresh logic in [lib/api.ts](../../frontend/lib/api.ts) from "any refresh failure logs you out" to:

| Refresh result | Before | After |
|---|---|---|
| 401/400 (token rejected) | Log out | Log out (`status < 500`) |
| 5xx (server error, e.g. a cold start) | Log out | **Stay logged in**, request fails, user can retry |
| Network error / timeout | Log out | **Stay logged in** |

And the profile page's error state gained a Logout button, because a user stuck on "Failed to load profile" with no way out is a trap. The code comment in `api.ts` mentions "a cold start" — consistent with a free-tier Render service that sleeps when idle *(inferred)*. Study: [05_AUTHENTICATION_AND_SECURITY/05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md](../05_AUTHENTICATION_AND_SECURITY/05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md).

## 5. Concepts this phase introduced

| Concept | Where to study it |
|---|---|
| Query parameters, ISO datetime validation, half-open date ranges | [09_FEATURE_WALKTHROUGHS/11_SHARE_STATEMENT.md](../09_FEATURE_WALKTHROUGHS/11_SHARE_STATEMENT.md) |
| Bulk `UPDATE` with `F()` expressions inside `atomic()` | [09_FEATURE_WALKTHROUGHS/09_SETTLE_NET_BALANCE.md](../09_FEATURE_WALKTHROUGHS/09_SETTLE_NET_BALANCE.md) |
| Canvas 2D rendering, Blob, Web Share API, clipboard fallback | [09_FEATURE_WALKTHROUGHS/11_SHARE_STATEMENT.md](../09_FEATURE_WALKTHROUGHS/11_SHARE_STATEMENT.md) |
| Distinguishing 4xx from 5xx in error handling | [06_FRONTEND/08_ERROR_HANDLING.md](../06_FRONTEND/08_ERROR_HANDLING.md) |

## 6. After the audit: data-integrity fixes (`646b8bd`)

The handbook audit (2026-11-07) recorded findings without changing code. On 2026-12-01, one commit fixed the ones that could corrupt money data or crash the server:

| Finding | Before | After |
|---|---|---|
| F1 | Editing a settled participant's amount: 200, change silently ignored, splits ≠ total | 400; payer's amount still editable |
| F18 | Payer change dropping the old payer: 200, old split left behind, splits ≠ total | 200, old payer's split deleted |
| F20 | Negative shares or total ≤ 0: saved | 400; zero shares allowed |
| F3 | Delete contact with only lend/borrow entries: 500 | 400 with a message |
| F4 | Settle amount `"abc"`: 500 | 400 via the shared `parse_amount()` helper |

It also added `DataIntegrityRegressionTests` (36 → 42 tests). Details: [04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md](../04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md) and [14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md](../14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md).

Previous: [Phase 5](06_PHASE_05_OPTIMIZATION.md) · Back to the [timeline](01_PROJECT_TIMELINE.md)
