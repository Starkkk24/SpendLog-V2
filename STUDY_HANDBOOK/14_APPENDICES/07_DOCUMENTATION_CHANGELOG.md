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
