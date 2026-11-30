# 01 — Project Timeline

> **Module:** 01 Project Evolution · **Evidence:** `git log` of all 61 commits on `main` (2026-04-21 → 2026-11-02), selected diffs, and the dated snapshots `CODEBASE_STATE.md` (2026-08-15) and `# File Tree: SpendLog-V2.md` (2026-08-17).

This chapter reconstructs how SpendLog was actually built. Commit dates and contents are facts (**Verified (git)**). The grouping into phases and any statement about *why* something was done are **reconstructions** — reasonable readings of the evidence, labelled where it matters.

---

## 1. The shape of the project over time

```mermaid
timeline
    title SpendLog development (commit dates)
    section Phase 1 · Foundations & auth
        2026-04-21 : Django project created
        2026-04-22 : accounts app + JWT login
        2026-04-27 : Signup endpoint
        2026-04-29 : Refresh + logout with blacklist
        2026-05-03 : Next.js login page
        2026-05-04 : Signup page, dashboard, auto-refresh
    section ~12-week gap
        May–July : no commits
    section Phase 2 · Data model & contacts
        2026-07-27 : First real schema (Contact, Transaction, Split)
        2026-07-29 : Contact API
        2026-08-18 : Service layer, signup flow
        2026-08-21 : Contacts page
    section Phase 3 · Transactions & settlement
        2026-09-30 : Transactions with splits
        2026-10-01 : Contact balance
        2026-10-02 : Settlement v1 (boolean)
        2026-10-03 : UI redesign 1.0, profile balance
        2026-10-05 : Settlement v2 (amount-based)
        2026-10-06 : Settlement-aware editing
        2026-10-07 : Lend/borrow, delete protection
        2026-10-09 : Calculator keypad
    section Phase 4 · Polish, PWA, first deploy
        2026-10-13 : Edit modal
        2026-10-17 : PWA + production settings + Vercel CORS
        2026-10-19 : Username normalisation
    section Phase 5 · Optimization
        2026-10-28 : Backend optimization-01, TanStack Query
        2026-10-29 : Optimization v1 + 541 lines of tests, Render host
    section Phase 6 · Sharing & session hardening
        2026-11-01 : Redesign, WhatsApp statement, settle-all, search
        2026-11-02 : Logout offline-safe, PNG statement, pending list
```

**What to notice:**
- The backend came first in every phase; the frontend followed the API.
- Two long pauses (May → late July, late August → late September) split the work into bursts.
- Tests arrived late (end of October), together with the performance work, and were written to *lock in* query counts.
- Most of the product (transactions, balances, settlement, lend/borrow) was built in just ten days (2026-09-30 → 2026-10-09).

## 2. Phase summary

| Phase | Dates | Commits | Theme | Chapter |
|---|---|---|---|---|
| 1 | 2026-04-21 → 05-04 | 16 | Django + JWT auth, first Next.js pages | [02_PHASE_01_FOUNDATIONS_AND_AUTH.md](02_PHASE_01_FOUNDATIONS_AND_AUTH.md) |
| 2 | 2026-07-27 → 08-28 | 7 | Database schema, contacts, service layer | [03_PHASE_02_DATA_MODEL_AND_CONTACTS.md](03_PHASE_02_DATA_MODEL_AND_CONTACTS.md) |
| 3 | 2026-09-30 → 10-09 | 18 | Transactions, splits, balances, settlement, lend/borrow, UI 1.0 | [04_PHASE_03_TRANSACTIONS_AND_SETTLEMENT.md](04_PHASE_03_TRANSACTIONS_AND_SETTLEMENT.md) |
| 4 | 2026-10-13 → 10-19 | 6 | Edit modal, PWA, production settings, deployment | [05_PHASE_04_UI_PWA_AND_DEPLOYMENT.md](05_PHASE_04_UI_PWA_AND_DEPLOYMENT.md) |
| 5 | 2026-10-28 → 10-29 | 5 | Query optimization, client caching, tests | [06_PHASE_05_OPTIMIZATION.md](06_PHASE_05_OPTIMIZATION.md) |
| 6 | 2026-11-01 → 11-02 | 9 | Statements, settle-all, search, session robustness | [07_PHASE_06_SHARING_AND_SESSION_HARDENING.md](07_PHASE_06_SHARING_AND_SESSION_HARDENING.md) |

> **Why not the ten-phase template?** The original plan for this handbook proposed phases such as "Backend development", "Frontend development", "API integration" and "Database integration". The history shows those happening *together*, feature by feature, so separate chapters for each would invent a sequence that never happened. Six evidence-based phases replace them.

## 3. Every commit

| Date | Hash | Message | Phase |
|---|---|---|---|
| 2026-04-21 | `88d83d7` | Initial commit | 1 |
| 2026-04-21 | `cfdd208` | setup: initialize Django backend and install dependencies | 1 |
| 2026-04-22 | `2541682` | feat: add accounts app and JWT login endpoint | 1 |
| 2026-04-27 | `0994e5d` | feat: added Signup backend | 1 |
| 2026-04-28 | `af9f61a` | feat: added route protection | 1 |
| 2026-04-29 | `d92e12d` | Remove tracked files that should be ignored | 1 |
| 2026-04-29 | `6dadc11` | Add .gitignore | 1 |
| 2026-04-29 | `e2f2e0a` | Untrack \_\_pycache\_\_ directories | 1 |
| 2026-04-29 | `7ead30f` | chore: added key to env | 1 |
| 2026-04-29 | `6425a37` | feat: added token refresh and logout view that blacklists refresh token | 1 |
| 2026-05-03 | `5e8b105` | feat: added frontend for Login | 1 |
| 2026-05-04 | `4407fbc` | feat: Signup Page created | 1 |
| 2026-05-04 | `684be5a` | feat: created Dashbaord page with logout button | 1 |
| 2026-05-04 | `43f9fdd` | feat: Added login and signup redirect in homepage | 1 |
| 2026-05-04 | `406bb28` | feat: added backend logout in logout button | 1 |
| 2026-05-04 | `092ce4b` | feat: Added auto refresh token | 1 |
| 2026-07-27 | `0242a16` | feat: implement initial database schema | 2 |
| 2026-07-27 | `3975885` | feat: Registered models to Admin | 2 |
| 2026-07-29 | `6898a87` | feat: complete Contact management backend | 2 |
| 2026-08-18 | `3c42192` | feat: integrate auth service and update frontend API flow | 2 |
| 2026-08-18 | `a89d9d1` | feat(auth): complete signup and authentication flow | 2 |
| 2026-08-21 | `706bdec` | feat(contacts): implement contact CRUD; serializer and view | 2 |
| 2026-08-28 | `bbc578e` | chore: Update README | 2 |
| 2026-09-30 | `0599265` | feat(transaction): Transaction Logic implemented | 3 |
| 2026-10-01 | `7e4061f` | refactor(transactions) : transaction page design updated bg-slate | 3 |
| 2026-10-01 | `a5f9f0a` | feat(contact balance): Contacts profile updated with balance logic and transaction log | 3 |
| 2026-10-02 | `e8ed379` | feat(Settlement): Implemented Transactions Split Settlement logic. | 3 |
| 2026-10-03 | `f7730ac` | feat(frontend): redesigned UI 1.0 | 3 |
| 2026-10-03 | `c020024` | fix: configure LAN access for frontend and backend | 3 |
| 2026-10-03 | `c81fe9d` | feat(frontend) : added sort feature | 3 |
| 2026-10-03 | `ac1a0d5` | feat(profile): added profile net balance | 3 |
| 2026-10-03 | `3ee00c9` | fix: resolved remaining amount function | 3 |
| 2026-10-04 | `a719bb7` | chore: updated baseURL, AllowedHosts, allowedDevOrigins | 3 |
| 2026-10-05 | `8570b2b` | feat(Settlement): Implemented Settlement-v2 | 3 |
| 2026-10-06 | `5f533bd` | feat(transaction): added settlement-aware transaction editing | 3 |
| 2026-10-07 | `c349dcc` | feat(transaction): improve transaction edit and detail UI | 3 |
| 2026-10-07 | `527acd0` | feat(contact): protect contacts from deletion | 3 |
| 2026-10-07 | `3a44bd2` | feat: add individual lend borrow transactions | 3 |
| 2026-10-08 | `ccef783` | feat(individualTransaction): protect and delete settled individual transactions | 3 |
| 2026-10-09 | `84ac18f` | feat(keypad): updated keypad design and logic | 3 |
| 2026-10-09 | `868086f` | fix(profile balance): updated profile balance logic to include individual transaction amount | 3 |
| 2026-10-13 | `34abbc2` | feat: frontend polish-1 | 4 |
| 2026-10-16 | `c6b1581` | fix(UI): fixed AmountKeypad overlap problem | 4 |
| 2026-10-17 | `12f080b` | feat(pwa): add installable PWA and offline fallback | 4 |
| 2026-10-17 | `9f02786` | chore(deploy): prepare Django production settings | 4 |
| 2026-10-17 | `691ff5c` | fix(cors): allow deployed Vercel frontend | 4 |
| 2026-10-19 | `423c7d1` | fix(auth): normalized username to exclude leading and trailing spaces | 4 |
| 2026-10-28 | `9f8923c` | feat: backend optimization-01 | 5 |
| 2026-10-28 | `5bac818` | feat: add TanStack Query caching to app pages | 5 |
| 2026-10-28 | `dde5ef7` | perf: optimize TanStack Query caching and refetching | 5 |
| 2026-10-29 | `16b79a8` | feat: optimization v1 | 5 |
| 2026-10-29 | `7779a9d` | fix: configure Render production host | 5 |
| 2026-11-01 | `7b2683b` | feat: UI Redesign\_1.0, WhatsApp statement sharing, new logo, timezone fix | 6 |
| 2026-11-01 | `c2a3996` | feat(UI): add search to Transactions page | 6 |
| 2026-11-01 | `c015e19` | feat: settle full net balance with a contact in one action | 6 |
| 2026-11-01 | `4ae7ec9` | feat: add search to contact detail page | 6 |
| 2026-11-01 | `dc6bb94` | feat: format WhatsApp statement as a monospace table | 6 |
| 2026-11-01 | `67599a7` | fix: keep session on transient token refresh failures | 6 |
| 2026-11-02 | `cd0a08b` | fix: allow logout when API is unreachable and end session on any 4xx refresh | 6 |
| 2026-11-02 | `2919a9e` | feat: share contact statement as a PNG image | 6 |
| 2026-11-02 | `8e648b9` | feat: list pending settlements by contact on profile page | 6 |
| 2026-11-11 | `d51e123` | docs: add SpendLog study handbook | — (after the audit) |
| 2026-12-01 | `646b8bd` | fix: block split/total mismatches on edit and reject bad amounts | — (after the audit; fixes F1, F3, F4, F18, F20, see [Phase 6 §6](07_PHASE_06_SHARING_AND_SESSION_HARDENING.md#6-after-the-audit-data-integrity-fixes-646b8bd)) |

## 4. Recurring patterns in the history

| Pattern | Evidence | Lesson |
|---|---|---|
| **The data model was redesigned in place, not replaced** | Migrations `0002`–`0007`: `signed_amount` → `amount`; `paid_by` → `payer_user`/`payer_contact`; `PROTECT` → `CASCADE` on splits; `settled` boolean → `settled_amount` decimal (with a data migration) | Migrations let a schema evolve with real data in it. See [07_DATABASE/06_MIGRATIONS.md](../07_DATABASE/06_MIGRATIONS.md). |
| **Features were made "settlement-aware" after settlement existed** | `5f533bd` (edit locks), `527acd0` (contact delete protection), `ccef783` (individual delete protection) | Adding a new state (money already repaid) forces you to revisit every write path. |
| **LAN testing on a phone shaped the code** | `c020024`, `a719bb7`, LAN IPs in `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `allowedDevOrigins`; the clipboard fallback in `ShareStatementSheet` comments | Mobile-first apps need real-device testing; it surfaces CORS, host and HTTPS-only API issues early. |
| **Tests were added to protect performance, not features** | `16b79a8` adds 539 test lines whose names are mostly `*_query_count_*` | Regression tests for query counts stop N+1 problems from silently coming back. |
| **Audit findings became regression tests** | `646b8bd` adds `DataIntegrityRegressionTests` (6 tests) alongside the fixes for F1, F3, F4, F18, F20 | Each fixed bug gets a test that fails on the old code, so the fix cannot be silently undone. |
| **Frontend robustness came from production experience** *(inferred)* | `67599a7` keeps the session on 5xx/network refresh failures; `cd0a08b` lets logout work when the API is down. The code comment mentions "a cold start". | A free-tier backend that sleeps produces 5xx/timeouts; logging users out on those is wrong. See [05_AUTHENTICATION_AND_SECURITY/05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md](../05_AUTHENTICATION_AND_SECURITY/05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md). |
| **Generated and local files were committed, then cleaned up** | `cfdd208` committed `__pycache__` and `db.sqlite3`; `d92e12d`/`e2f2e0a` removed them. `public/sw.js` is still committed. | A `.gitignore` belongs in the first commit. |

## 5. How documentation drifted

| Document | Written | What it says | What happened afterwards |
|---|---|---|---|
| `CODEBASE_STATE.md` | 2026-08-15 | "No endpoints exist yet for `Transaction` or `TransactionSplit`"; "simplejwt missing from requirements.txt" | Transactions arrived 09-30; simplejwt added to requirements on 10-17 |
| `README.md` | 2026-08-28 | "PHASE 5 — Balance Engine ⬜" | Balances built 10-01 → 11-02 |

> **Why it matters:** a status document that is not updated becomes misleading. This handbook avoids the problem by tying itself to an audited commit and keeping a changelog.

## Related chapters
- [02_SYSTEM_ARCHITECTURE/08_ARCHITECTURAL_DECISIONS.md](../02_SYSTEM_ARCHITECTURE/08_ARCHITECTURAL_DECISIONS.md) — the decisions these phases produced
- [11_DEPLOYMENT_AND_PRODUCTION/02_GIT_AND_GITHUB_WORKFLOW.md](../11_DEPLOYMENT_AND_PRODUCTION/02_GIT_AND_GITHUB_WORKFLOW.md) — the commit conventions used
