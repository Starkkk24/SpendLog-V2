# Appendix 07 — Documentation Changelog

> Record every update to this handbook here, newest first. Include the application commit the update was checked against.

---

## How to add an entry

```markdown
### YYYY-MM-DD — <short title>
- **Checked against:** commit `<hash>`
- **Changed chapters:** …
- **Why:** code change / correction / new chapter
- **Inventory updated:** yes/no (PROJECT_INVENTORY.md section …)
```

---

### 2026-12-01 — Data-integrity fixes (F1, F3, F4, F18, F20)
- **Checked against:** commit `646b8bd` ("fix: block split/total mismatches on edit and reject bad amounts"). Diff reviewed against `d51e123`; application files changed by that commit: `backend/accounts/serializers.py`, `views.py`, `tests.py`.
- **What the code change did:**
  - `TransactionSerializer.validate()`: total must be > 0; split amounts must be ≥ 0 (zero allowed). New finding **F20**, found and fixed in the same commit.
  - `TransactionSerializer.update()`: a settled participant's amount can no longer change (the previously unreachable check now runs, **F1**); the original payer is always skipped by that check; the old payer's split is deleted when left out during a payer change (**F18**).
  - `contact_detail` DELETE also refuses contacts with lend/borrow entries (**F3**).
  - New helper `parse_amount()` used by both settle views; non-numeric, `NaN` and `Infinity` amounts → 400 (**F4**).
  - New test class `DataIntegrityRegressionTests` (6 tests).
- **Changed chapters:**
  - Content: `04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md` (new §4.3 on the settled-participant lock, rewritten §4.4 removal rule, updated flowchart and scenarios, F1/F18 explained as fixed history, new exercise), `04_BACKEND/04_FUNCTION_BASED_VIEWS.md` (contact delete, new `parse_amount` walkthrough), `04_BACKEND/10_BACKEND_FUNCTION_REFERENCE.md` (new `parse_amount` entry), `03_FOUNDATION_CONCEPTS/01_PYTHON_CONCEPTS_USED.md` (exception example), `07_DATABASE/04_KEYS_CONSTRAINTS_AND_ON_DELETE.md`, `12_TESTING_AND_DEBUGGING/02_BACKEND_TEST_SUITE_WALKTHROUGH.md` (new test class section, patterns, coverage gaps), `09_FEATURE_WALKTHROUGHS/02`, `03`, `05`, `06`, `14_APPENDICES/01_API_ENDPOINT_REFERENCE.md`, `14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md` (F1/F3/F4/F18 marked fixed, F20 added), `01_PROJECT_EVOLUTION/01_PROJECT_TIMELINE.md` and `07_PHASE_06_…` (new §6).
  - Status lines and counts: `02_SYSTEM_ARCHITECTURE/01`, `02`, `04`, `06`, `07`; `01_PROJECT_EVOLUTION/04_PHASE_03_…`; `04_BACKEND/01`, `06`, `09`; `05_AUTHENTICATION_AND_SECURITY/09_SECURITY_REVIEW.md`; `06_FRONTEND/07`, `08`; `12_TESTING_AND_DEBUGGING/06`; `13_INTERVIEW_PREPARATION/03`, `08`; `00_START_HERE/03_GLOSSARY.md`.
  - Line references: 103 `views.py`/`serializers.py` line references across 24 chapters were shifted to match the new line numbers (mapping checked line by line against both file versions), plus 4 bare-number link labels in the function reference.
- **Inventory updated:** yes. `PROJECT_INVENTORY.md` header, §2 sizes, §3 (helpers, tests), §4 endpoint #8, §10 test table and run result, §12 features 2 and 6, §13 findings F1/F3/F4/F18 marked fixed, F20 added.
- **Learning progress updated:** yes. M2 count, M9 worked example, two new self-checks, the "Coming back" step now points at the last-update commit, and a new "Journey of Data" learning-approach section.
- **Executed:** backend tests with `USE_SUPABASE=False`: **Ran 42 tests — OK**. Before/after probes for every fixed finding on a throwaway SQLite database.
- **Not changed:** application code (this update was documentation only). Open findings (F2, F5–F17, F19) remain as recorded.

### 2026-11-07 — Handbook created
- **Checked against:** commit `8e648b9` ("feat: list pending settlements by contact on profile page", 2026-11-02).
- **Created:** `STUDY_HANDBOOK/` with 15 modules: README, `00_START_HERE` (guide, overview, roadmap, glossary, **PROJECT_INVENTORY.md**, **LEARNING_PROGRESS.md**), `01_PROJECT_EVOLUTION` through `14_APPENDICES`.
- **Audit method:** full read of the backend; full read of frontend services, libraries, hooks, layouts and pages; function-level read of the large modal components; git history and key diffs; Next.js behaviour checked against the docs bundled in `node_modules/next/dist/docs`.
- **Executed during the audit (all against throwaway in-memory SQLite databases, with `USE_SUPABASE=False`):**
  - backend test suite — 36 tests, OK;
  - behaviour probes that confirmed findings F1–F7, F17, F18 and the logout/refresh behaviour;
  - before/after query counts using the views from commit `423c7d1` versus the current views on one dataset;
  - real JSON responses and SQL statements captured for documentation;
  - `makemigrations --check --dry-run` (no changes), `check --deploy` (4 warnings), `tsc --noEmit` (passes), ESLint (8 errors, 85 warnings);
  - `buildStatementMessage` compiled and run with sample rows for the statement example.
- **Not executed:** anything against Supabase, Render or Vercel; a production build; the frontend in a browser.
- **Application files changed:** none. All probe scripts lived outside the repository.
- **Structure deviations from the original plan, and why:**
  - `01_PROJECT_EVOLUTION` uses six evidence-based phases instead of ten generic ones (the history shows backend, frontend and integration work happening together, feature by feature).
  - Merged chapters to avoid duplication: backend file tree into *Django Project Structure*; class-based views with *APIView/ViewSets* (ViewSets are not used); *Access/Refresh Token Flow* with *Logout and Token Refresh*; *DRF Authentication and Permissions* with *Backend Route Protection*; *Axios Client* with *Axios Interceptors*; *Pages/Layouts/Components* with *State and Props*; *SQLite/PostgreSQL* with *Supabase Connection*.
  - `08_PWA` has three chapters instead of six — the implementation is small (manifest, one service worker, one offline page).
  - Added: `04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md` (dedicated to `TransactionSerializer`), `05_AUTHENTICATION_AND_SECURITY/09_SECURITY_REVIEW.md`, `14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md`.
  - Renamed: *SQL Profiling and Request Timing* → *Measuring Queries and Timing* (no profiling or timing exists in the repo; the chapter documents what does and how to add timing).
- **Existing documentation:** `README.md`, `CODEBASE_STATE.md` and `# File Tree: SpendLog-V2.md` were read and left untouched; their accurate parts are reused and their drift is recorded in the inventory.
