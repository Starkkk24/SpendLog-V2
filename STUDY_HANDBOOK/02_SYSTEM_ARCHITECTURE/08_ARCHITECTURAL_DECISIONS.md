# 08 — Architectural Decisions

> **Module:** 02 System Architecture · **Format:** lightweight decision records (ADRs)

Each record states **what** was decided (verified in code), **why** (known if a comment or commit says so; otherwise *inferred*), the **trade-offs**, and what you would reconsider. These records are the backbone of the "defend your project" interview chapter.

---

### ADR-01 · Separate frontend (Next.js) and backend (Django REST API)
- **Decision:** two independent apps that talk over HTTP/JSON, deployed to different hosts.
- **Why (inferred):** each half uses the ecosystem it is best at — Django's ORM/admin/auth, React's UI model — and either can be replaced without touching the other.
- **Trade-offs:** CORS configuration; two deployments; no shared types; an extra network hop for every piece of data.
- **Reconsider if:** you wanted server-rendered pages with data (Next.js server components could call Django directly from the server).

### ADR-02 · JWT bearer tokens instead of Django sessions
- **Decision:** SimpleJWT, access 10 min / refresh 7 days, tokens in `localStorage`, `Authorization: Bearer` header.
- **Why (inferred):** frontend and backend live on different domains (`vercel.app` vs `onrender.com`); cookie sessions across sites need `SameSite=None`, CSRF tokens and careful CORS-with-credentials. Bearer tokens avoid all of that.
- **Trade-offs:** `localStorage` is readable by any injected script (XSS); logout cannot instantly kill an access token (it lives up to 10 minutes); refresh logic must be written by hand (it is, in `lib/api.ts`).
- **Reconsider if:** you put both behind one domain, or stored the refresh token in an `HttpOnly` cookie.

### ADR-03 · One Django app (`accounts`) for everything
- **Decision:** auth, contacts, transactions, settlement and reporting live in one app, one `views.py`, one flat `urls.py`.
- **Why (inferred):** started as an auth app (Phase 1); domain models were added to it rather than a new app. Simple to navigate at this size.
- **Trade-offs:** `views.py` is ~960 lines; the app name no longer describes its content.
- **Reconsider if:** the backend grows — split into `accounts` and a money app, each with its own `urls.py` and `include()`.

### ADR-04 · Function-based views with `@api_view`, no ViewSets
- **Decision:** 15 function views and 3 small `APIView` classes.
- **Why (inferred):** every endpoint has custom logic (ownership, settlement rules, computed balances), so generic views would need many overrides. Functions keep the logic explicit and readable top to bottom.
- **Trade-offs:** repeated code (two identical split-authorization blocks; two identical settle-amount parsers); no automatic browsable-API forms for every action.
- **Reconsider if:** endpoints become plain CRUD — `ModelViewSet` + a router would remove boilerplate.

### ADR-05 · Contacts are not users
- **Decision:** a `Contact` is a name owned by one user; contacts cannot log in or see anything.
- **Why (inferred):** SpendLog is a personal ledger — *your* record of money with people, not a shared group app.
- **Trade-offs:** two people both using SpendLog keep separate, unsynchronised records of the same debt. Every "participant" field needs a user-or-contact choice.
- **Reconsider if:** you wanted shared groups like Splitwise — you would link contacts to accounts and add invitations.

### ADR-06 · "User or contact" as two nullable foreign keys
- **Decision:** `Transaction.payer_user` / `payer_contact` and `TransactionSplit.user` / `contact`, with "exactly one" enforced in the serializer.
- **Why (known from history):** the first schema only allowed a contact payer, which could not represent *you* paying (migration `0003` fixed it).
- **Trade-offs:** the database itself allows rows with both or neither set; every query needs `Q(... user ...) | Q(... contact ...)`; keys like `f"user:{id}"`/`f"contact:{id}"` are built in Python to compare participants.
- **Reconsider if:** you add a `CheckConstraint` (`(payer_user IS NULL) <> (payer_contact IS NULL)`), or model "you" as a special `Contact` row per user so every participant is a contact.

### ADR-07 · Settlement stored as an amount, not a flag
- **Decision:** `settled_amount` decimal on each split and individual transaction (migration `0006`).
- **Why (known):** settlement v1 used a boolean and could not express partial repayments; v2 replaced it with a data migration.
- **Trade-offs:** settlements are not a history — you know *how much* has been repaid, not *when* or in how many steps; "unsettle" resets to 0 rather than undoing the last payment.
- **Reconsider if:** you need an audit trail — a `Settlement` table (amount, date, split) whose sum is the settled amount.

### ADR-08 · The payer's own share is auto-settled
- **Decision:** on create, the payer's split gets `settled_amount = amount` ([serializers.py:242-255](../../backend/accounts/serializers.py#L242-L255)).
- **Why (inferred):** the payer does not owe themselves; marking their share settled makes "remaining" sums mean "what others still owe".
- **Trade-offs:** settlement on the payer's split is "not real", which `update()` and the edit modal must special-case (`real_settlement_exists`, `hasRealSettlement`).

### ADR-09 · Balances computed on read, not stored
- **Decision:** no balance column anywhere; `contact_ledger`/`ledger_balance` and `profile_balance_view` compute from rows on each request.
- **Why (inferred):** a stored balance would need updating on every create/edit/delete/settle and could drift; computing is always correct.
- **Trade-offs:** cost grows with history size (mitigated by constant query counts; the Python loop is still O(rows)); filtering happens in Python, not SQL.
- **Reconsider if:** a user accumulates many thousands of rows — move the sums into SQL with `aggregate(Sum(...))` or materialise balances.

### ADR-10 · Ownership enforced by scoping every query
- **Decision:** views fetch objects *through* the owner (`Contact.objects.get(id=…, owner=user)`, `get_user_transactions(user)`); missing or foreign objects both return 404.
- **Why (verified by tests):** `test_other_users_contact_returns_404_without_data` asserts the 404 for a foreign contact is identical to the 404 for a non-existent one "so contact existence isn't leaked".
- **Trade-offs:** each new endpoint must remember to scope; there is no reusable permission class to forget or not.

### ADR-11 · Server data in TanStack Query, writes without `useMutation`
- **Decision:** reads use `useQuery`; writes call services directly and then `invalidateQueries` with broad prefixes.
- **Why (known from commits):** caching was added in an optimization pass (`5bac818`) to stop refetching on every navigation.
- **Trade-offs:** no built-in mutation state (`isPending`) — pages keep their own `submitting`/`saving` flags; broad invalidation sometimes refetches more than needed.

### ADR-12 · PWA without runtime caching
- **Decision:** precache the build and an `/offline` page; never cache pages or API responses.
- **Why (known):** comment in `app/sw.ts`: "authenticated pages and API responses must not be cached."
- **Trade-offs:** no offline reading or writing.

### ADR-13 · SQLite locally, PostgreSQL in production, switched by one flag
- **Decision:** `USE_SUPABASE=True` selects PostgreSQL; anything else uses `db.sqlite3`.
- **Trade-offs:** subtle differences between the two engines (types, locking, case sensitivity) can hide bugs locally. Tests run on SQLite unless you point them elsewhere.
- **Watch out:** the local `backend/.env` currently has `USE_SUPABASE=True`, so local commands talk to the remote database. See [11_DEPLOYMENT_AND_PRODUCTION/05_SUPABASE_PRODUCTION_DATABASE.md](../11_DEPLOYMENT_AND_PRODUCTION/05_SUPABASE_PRODUCTION_DATABASE.md).

### ADR-14 · Tests that assert query counts
- **Decision:** most backend tests use `CaptureQueriesContext`/`assertNumQueries` to pin the number of SQL queries.
- **Why (known):** added in the same commit as the N+1 fixes, so the fixes cannot silently regress.
- **Trade-offs:** tests must be updated when a legitimate change adds a query.

## Related chapters
- [13_INTERVIEW_PREPARATION/08_PROJECT_DEFENCE_QUESTIONS.md](../13_INTERVIEW_PREPARATION/08_PROJECT_DEFENCE_QUESTIONS.md)
- [05_AUTHENTICATION_AND_SECURITY/09_SECURITY_REVIEW.md](../05_AUTHENTICATION_AND_SECURITY/09_SECURITY_REVIEW.md)
