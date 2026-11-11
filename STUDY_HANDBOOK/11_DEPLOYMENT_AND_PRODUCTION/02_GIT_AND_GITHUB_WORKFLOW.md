# 02 — Git and GitHub Workflow

> **Module:** 11 Deployment & Production · **Evidence:** `git log` (61 commits), `git branch -a`, `git remote -v`, `.gitignore` files

---

## 1. What the history shows

| Fact | Value |
|---|---|
| Remote | `origin` → `https://github.com/Starkkk24/SpendLog-V2.git` |
| Branches | `main` only (local and remote) |
| Authors | 1 |
| Merge commits / PRs | None visible — every commit is directly on `main` |
| Commit message style | Mostly *Conventional Commits*: `feat:`, `fix:`, `chore:`, `perf:`, `refactor:`, `setup:`, often with a scope (`feat(Settlement):`, `fix(auth):`) |

Message prefixes in the 61 commits (Verified (git)):

| Prefix | Meaning | Example |
|---|---|---|
| `feat` | New capability | `feat: settle full net balance with a contact in one action` |
| `fix` | Bug fix | `fix: keep session on transient token refresh failures` |
| `perf` | Performance | `perf: optimize TanStack Query caching and refetching` |
| `refactor` | Restructure without behaviour change | `refactor(transactions) : transaction page design updated bg-slate` |
| `chore` | Maintenance | `chore(deploy): prepare Django production settings` |
| `setup` | Project setup | `setup: initialize Django backend and install dependencies` |

## 2. What is ignored

| File | Ignores |
|---|---|
| Root `.gitignore` | `__pycache__/`, `*.pyc`, `*.pyo`, `db.sqlite3`, `*.log`, `.env`, `venv/`, `env/`, `.venv/`, `.DS_Store`, `Thumbs.db`, `/backend/staticfiles/` |
| `frontend/.gitignore` | `/node_modules`, `/.next/`, `/out/`, `/build`, `.env*`, `.vercel`, `*.tsbuildinfo`, `next-env.d.ts`, … |

Not ignored but generated: `frontend/public/sw.js` (F15).

## 3. How deployments are triggered *(Not verifiable from repo)*

Vercel and Render both commonly deploy automatically when `main` is pushed to GitHub. Nothing in the repository configures this, so check each dashboard:

- **Vercel:** Project → Settings → Git (production branch, root directory `frontend`).
- **Render:** Service → Settings → Build & Deploy (branch, auto-deploy, root directory `backend`).

## 4. A safer workflow for the future *(suggestion)*

```mermaid
gitGraph
    commit id: "main"
    branch feature/settle-race-fix
    checkout feature/settle-race-fix
    commit id: "test: reproduce double settle"
    commit id: "fix: atomic conditional update"
    checkout main
    merge feature/settle-race-fix id: "PR merged after CI"
    commit id: "auto-deploy"
```

| Practice | Benefit |
|---|---|
| Short-lived feature branches + pull requests | Vercel builds a **preview** of each PR (remember CORS: preview URLs are not in the allow-list) |
| CI running `python manage.py test` (with `USE_SUPABASE=False`), `npx tsc --noEmit`, `npm run lint` | Breakages caught before deploy |
| `makemigrations --check --dry-run` in CI | No forgotten migrations |
| Tag releases | Easy rollback reference |
| Keep generated files out of git | Cleaner diffs |

## 5. Useful commands for studying this repository

| Goal | Command |
|---|---|
| Timeline | `git log --format='%h %ad %s' --date=short --reverse` |
| What a commit changed | `git show --stat <hash>` |
| A file at an old commit | `git show 423c7d1:backend/accounts/views.py` |
| When a line appeared | `git log -S "get_user_transactions" --oneline` |
| Who changed a line last | `git blame -L 141,153 backend/accounts/views.py` |

## Related chapters
- [01_PROJECT_EVOLUTION/01_PROJECT_TIMELINE.md](../01_PROJECT_EVOLUTION/01_PROJECT_TIMELINE.md)
- [10_COMPLETE_DEPLOYMENT_LIFECYCLE.md](10_COMPLETE_DEPLOYMENT_LIFECYCLE.md)
