# LEARNING_PROGRESS — Your Study Tracker

> **Control file 2 of 2.** [PROJECT_INVENTORY.md](PROJECT_INVENTORY.md) records what the *code* does. This file records what *you* understand. Edit it freely — tick boxes, add dates, write notes in your own words. It is the one file in the handbook meant to change every study session.

---

## How to use this file

1. Follow the module order in [02_STUDY_ROADMAP.md](02_STUDY_ROADMAP.md).
2. After each chapter, try the **"Can I explain…"** checks below **without looking at the chapter**. Tick a box only when you could say the answer out loud to someone else.
3. Rate each module with the confidence scale. Be honest; a 2 you know is a 2 is more useful than a 4 you hope is a 4.
4. Log each session at the bottom (date, what you covered, what was confusing).
5. When you return after a long break, start with **[Section 4 — Coming back after time away](#4-coming-back-after-time-away)**.

### My learning approach: the Journey of Data (set 2026-12-01)

I learn the full stack by following **one piece of data** through SpendLog, in this order:

1. **Data travel first.** Where the data starts (a form in the UI), every hop it makes, and where it ends (a database row), plus the return trip back to the screen.
2. **The standard layout around it.** Which conventional file does each hop: `services/` and `lib/api.ts` on the frontend; `urls.py`, `views.py`, `serializers.py` and `models.py` on the backend; migrations for the database.
3. **The jumps between layers.** How the data changes shape at each boundary: form state → JSON → Python dict → validated data → model → SQL row, and back.

Chapters that follow this path: [02_SYSTEM_ARCHITECTURE/07_DATA_FLOW_ARCHITECTURE.md](../02_SYSTEM_ARCHITECTURE/07_DATA_FLOW_ARCHITECTURE.md), [02_SYSTEM_ARCHITECTURE/06_REQUEST_RESPONSE_LIFECYCLE.md](../02_SYSTEM_ARCHITECTURE/06_REQUEST_RESPONSE_LIFECYCLE.md), [02_SYSTEM_ARCHITECTURE/05_FRONTEND_BACKEND_CONNECTION.md](../02_SYSTEM_ARCHITECTURE/05_FRONTEND_BACKEND_CONNECTION.md), and the "Data transformation" section of every [feature walkthrough](../09_FEATURE_WALKTHROUGHS/README.md).

**Confidence scale**

| Score | Meaning |
|---|---|
| 0 | Not started |
| 1 | Read it, but could not explain it |
| 2 | Can explain the idea, but not where it lives in SpendLog |
| 3 | Can explain it *and* point to the SpendLog file and function |
| 4 | Can change or debug it without the handbook |
| 5 | Can defend design choices and trade-offs in an interview |

---

## 1. Module dashboard

Update the "Score" and "Last reviewed" columns as you go.

| # | Module | Chapters | Score (0–5) | Last reviewed |
|---|---|---|---|---|
| 00 | Start Here (overview, glossary, inventory) | [00_START_HERE](00_HANDBOOK_GUIDE.md) | 0 | — |
| 01 | Project evolution | [01_PROJECT_EVOLUTION](../01_PROJECT_EVOLUTION/01_PROJECT_TIMELINE.md) | 0 | — |
| 02 | System architecture | [02_SYSTEM_ARCHITECTURE](../02_SYSTEM_ARCHITECTURE/01_COMPLETE_SYSTEM_OVERVIEW.md) | 0 | — |
| 03 | Foundation concepts | [03_FOUNDATION_CONCEPTS](../03_FOUNDATION_CONCEPTS/01_PYTHON_CONCEPTS_USED.md) | 0 | — |
| 04 | Backend (Django + DRF) | [04_BACKEND](../04_BACKEND/01_DJANGO_PROJECT_STRUCTURE.md) | 0 | — |
| 05 | Authentication and security | [05_AUTHENTICATION_AND_SECURITY](../05_AUTHENTICATION_AND_SECURITY/01_AUTHENTICATION_VS_AUTHORIZATION.md) | 0 | — |
| 06 | Frontend (Next.js, Axios, TanStack Query) | [06_FRONTEND](../06_FRONTEND/01_FRONTEND_FILE_TREE.md) | 0 | — |
| 07 | Database | [07_DATABASE](../07_DATABASE/01_DATABASE_FILE_AND_SCHEMA_MAP.md) | 0 | — |
| 08 | PWA | [08_PWA](../08_PWA/01_PWA_FUNDAMENTALS.md) | 0 | — |
| 09 | Feature walkthroughs | [09_FEATURE_WALKTHROUGHS](../09_FEATURE_WALKTHROUGHS/README.md) | 0 | — |
| 10 | Optimization and performance | [10_OPTIMIZATION_AND_PERFORMANCE](../10_OPTIMIZATION_AND_PERFORMANCE/01_PERFORMANCE_OVERVIEW.md) | 0 | — |
| 11 | Deployment and production | [11_DEPLOYMENT_AND_PRODUCTION](../11_DEPLOYMENT_AND_PRODUCTION/01_DEPLOYMENT_ARCHITECTURE.md) | 0 | — |
| 12 | Testing and debugging | [12_TESTING_AND_DEBUGGING](../12_TESTING_AND_DEBUGGING/01_TESTING_FUNDAMENTALS.md) | 0 | — |
| 13 | Interview preparation | [13_INTERVIEW_PREPARATION](../13_INTERVIEW_PREPARATION/01_TWO_MINUTE_PROJECT_EXPLANATION.md) | 0 | — |

---

## 2. "Can I explain…" checklists

### 2.1 The big picture
- [ ] What SpendLog does, in two sentences, to a non-programmer.
- [ ] The three deployed pieces (Vercel, Render, Supabase) and what each one runs.
- [ ] Why a `Transaction` and a `TransactionSplit` are separate models.
- [ ] The difference between a group expense (`Transaction`) and an `IndividualTransaction`.
- [ ] What "settled amount" means and why it is a number rather than a true/false flag.

### 2.2 Python and Django foundations
- [ ] What `class LoginAPI(APIView):` means — class, inheritance, and why `post(self, request)` runs on a POST.
- [ ] What a decorator is, and what `@api_view(["GET", "POST"])` and `@permission_classes([IsAuthenticated])` each do.
- [ ] What `self` refers to inside `TransactionSerializer.validate`.
- [ ] Project vs app: why `backend/backend/` and `backend/accounts/` are different things.
- [ ] How Django turns `/contacts/5/` into a call to `contact_detail(request, pk=5)`.
- [ ] What `with transaction.atomic():` guarantees in `TransactionSerializer.create`.

### 2.3 DRF and serializers
- [ ] The full serializer lifecycle: `data=` → `is_valid()` → `validate()` → `validated_data` → `save()` → `create()`/`update()` → `.data`.
- [ ] Why `serializer.save(owner=request.user)` is used for contacts instead of trusting the client.
- [ ] What `SerializerMethodField` is and why `payer_contact_name` uses it.
- [ ] Why `TransactionSerializer` needs `context={"request": request}`.
- [ ] The validation rules for a transaction (total > 0, exactly one payer, no negative shares, …, split total). See [07_VALIDATION_AND_SAVE_LIFECYCLE.md §2](../04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md).
- [ ] How `update()` decides whether the total or payer is locked.
- [ ] Why the payer's split is skipped by the "settled participant" lock, and what bug F1 was (unreachable code after a `raise`).
- [ ] Why `except (ValueError, TypeError)` was not enough for `Decimal("abc")`, and why `parse_amount` also checks `is_finite()`.

### 2.4 Database and ORM
- [ ] Draw the ER diagram from memory (five tables, their foreign keys).
- [ ] What `on_delete=PROTECT` vs `CASCADE` does in SpendLog, with one example each.
- [ ] What `related_name="splits"` lets you write in Python.
- [ ] What `Q(...) | Q(...)` produces in SQL.
- [ ] What a migration is, and what the `RunPython` in migration `0006` did.
- [ ] How the same code runs on SQLite locally and PostgreSQL on Supabase.

### 2.5 Authentication and security
- [ ] Authentication vs authorization, using SpendLog examples.
- [ ] The three parts of a JWT, and why the payload is readable but cannot be forged.
- [ ] Access vs refresh token: lifetimes in SpendLog and what each is used for.
- [ ] The full login flow from button click to `localStorage`.
- [ ] What happens, step by step, when an access token expires during a request.
- [ ] What logout does on the server, and what it does *not* do.
- [ ] Why hiding a page on the frontend is not security, and where SpendLog really enforces access.
- [ ] How SpendLog stops user A from reading user B's contact (two different mechanisms: 404 filter and 403 check).

### 2.6 Frontend
- [ ] What `"use client"` means and why almost every SpendLog page has it.
- [ ] What the `(auth)` and `(main)` folders do to URLs.
- [ ] Why API calls live in `services/` instead of inside components.
- [ ] What `axios.create({ baseURL })` gives you, and where `NEXT_PUBLIC_API_URL` comes from.
- [ ] The request interceptor and response interceptor in `lib/api.ts`, line by line.
- [ ] Why `refreshPromise` exists.
- [ ] What a query key is; list four of SpendLog's.
- [ ] What `invalidateQueries({ queryKey: ["contactBalance"] })` refreshes (hint: prefix matching).
- [ ] Why the edit modal uses `setQueryData` instead of refetching.

### 2.7 Features (one tick per walkthrough)
- [ ] Authentication session
- [ ] Contact management
- [ ] Creating a split transaction
- [ ] Viewing, searching and sorting transactions
- [ ] Editing and deleting a transaction
- [ ] Settling a split
- [ ] Individual lend/borrow
- [ ] Contact balance and ledger
- [ ] Settle net balance
- [ ] Profile balance and pending settlements
- [ ] Sharing a statement

### 2.8 Performance, deployment, testing
- [ ] The N+1 problem, demonstrated with SpendLog's transaction list (42 → 4 queries).
- [ ] `select_related` vs `prefetch_related` — which one SpendLog uses where, and why.
- [ ] Why SpendLog's tests count queries instead of measuring time.
- [ ] What Gunicorn and WhiteNoise each do on Render.
- [ ] Why `NEXT_PUBLIC_API_URL` must be set *before* the Vercel build.
- [ ] What CORS is and which setting allows the Vercel site to call Render.
- [ ] How to run the backend tests **without** touching the Supabase database.

---

## 3. Practical milestones

These prove understanding better than reading. Tick each one when done.

| # | Milestone | Where to start | Done |
|---|---|---|---|
| M1 | Run backend and frontend locally and log in | [14_APPENDICES/03_COMMAND_REFERENCE.md](../14_APPENDICES/03_COMMAND_REFERENCE.md) | [ ] |
| M2 | Run the 42 backend tests safely | [12_TESTING_AND_DEBUGGING/02_BACKEND_TEST_SUITE_WALKTHROUGH.md](../12_TESTING_AND_DEBUGGING/02_BACKEND_TEST_SUITE_WALKTHROUGH.md) | [ ] |
| M3 | Call `/login/` and `/contacts/` by hand with curl or Postman | [12_TESTING_AND_DEBUGGING/03_API_TESTING_MANUALLY.md](../12_TESTING_AND_DEBUGGING/03_API_TESTING_MANUALLY.md) | [ ] |
| M4 | Decode one of your own access tokens and read its payload | [05_AUTHENTICATION_AND_SECURITY/03_JWT_FUNDAMENTALS.md](../05_AUTHENTICATION_AND_SECURITY/03_JWT_FUNDAMENTALS.md) | [ ] |
| M5 | Watch a token refresh happen in the browser's Network tab | [06_FRONTEND/05_AXIOS_CLIENT_AND_INTERCEPTORS.md](../06_FRONTEND/05_AXIOS_CLIENT_AND_INTERCEPTORS.md) | [ ] |
| M6 | Use TanStack Query Devtools to watch a key go stale and refetch | [06_FRONTEND/06_TANSTACK_QUERY_AND_CACHE.md](../06_FRONTEND/06_TANSTACK_QUERY_AND_CACHE.md) | [ ] |
| M7 | Reproduce the N+1 problem by removing `prefetch_related` in a scratch branch and watching the test fail | [10_OPTIMIZATION_AND_PERFORMANCE/08_OPTIMIZATION_V1_CASE_STUDY.md](../10_OPTIMIZATION_AND_PERFORMANCE/08_OPTIMIZATION_V1_CASE_STUDY.md) | [ ] |
| M8 | Write one new backend test (suggested: signup rejects mismatched passwords) | [12_TESTING_AND_DEBUGGING/02_BACKEND_TEST_SUITE_WALKTHROUGH.md](../12_TESTING_AND_DEBUGGING/02_BACKEND_TEST_SUITE_WALKTHROUGH.md) | [ ] |
| M9 | Fix one item from the known-issues list in a branch, with a test (worked example: `646b8bd` fixed F1, F3, F4, F18, F20 with `DataIntegrityRegressionTests`. Pick a still-open one, such as F2 or F6) | [14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md](../14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md) | [ ] |
| M10 | Give the two-minute project explanation out loud, timed | [13_INTERVIEW_PREPARATION/01_TWO_MINUTE_PROJECT_EXPLANATION.md](../13_INTERVIEW_PREPARATION/01_TWO_MINUTE_PROJECT_EXPLANATION.md) | [ ] |

---

## 4. Coming back after time away

If you have not touched SpendLog for weeks or months, do this in order (about 90 minutes):

1. **10 min** — Read [01_PROJECT_OVERVIEW.md](01_PROJECT_OVERVIEW.md) and the diagram in [02_SYSTEM_ARCHITECTURE/01_COMPLETE_SYSTEM_OVERVIEW.md](../02_SYSTEM_ARCHITECTURE/01_COMPLETE_SYSTEM_OVERVIEW.md).
2. **5 min** — Run `git log --oneline -15` and compare with the "Last handbook update" commit in [PROJECT_INVENTORY.md](PROJECT_INVENTORY.md) (currently `646b8bd`). Anything newer is not yet in this handbook.
3. **15 min** — Re-read the endpoint table (inventory §4) and the services table (inventory §5.2).
4. **20 min** — Re-read [06_REQUEST_RESPONSE_LIFECYCLE.md](../02_SYSTEM_ARCHITECTURE/06_REQUEST_RESPONSE_LIFECYCLE.md); it ties every layer together.
5. **20 min** — Do milestones M1 and M2 again.
6. **20 min** — Re-read the feature walkthrough for whatever you are about to change.

Then re-score your modules in Section 1.

---

## 5. Spaced review plan

Concepts fade unless revisited. After first finishing a module, review it on this schedule:

| Review | When | What to do |
|---|---|---|
| 1st | Next day | Redo that module's "Can I explain…" boxes from memory |
| 2nd | After 1 week | Answer that module's interview questions in [13_INTERVIEW_PREPARATION](../13_INTERVIEW_PREPARATION/01_TWO_MINUTE_PROJECT_EXPLANATION.md) |
| 3rd | After 1 month | Do the practical exercise at the end of one related feature walkthrough |

---

## 6. Questions I still have

Write questions here as they come up. When you find the answer, move it to the notes column with the chapter that answered it.

| Date | Question | Answer / where I found it |
|---|---|---|
| | | |

---

## 7. Session log

| Date | Duration | Chapters covered | Confusing parts | Next step |
|---|---|---|---|---|
| | | | | |
