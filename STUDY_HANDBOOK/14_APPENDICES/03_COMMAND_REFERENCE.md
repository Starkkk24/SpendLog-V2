# Appendix 03 — Command Reference

> Commands assume Linux/macOS shells; PowerShell equivalents are noted where they differ. **`USE_SUPABASE=False` keeps Django on local SQLite** — important while `backend/.env` contains `USE_SUPABASE=True`.

---

## First-time setup (milestone M1)

```bash
# Backend
cd backend
python -m venv venv                       # once (a venv already exists locally)
source venv/bin/activate                  # PowerShell: venv\Scripts\Activate.ps1
pip install -r requirements.txt
# make sure backend/.env has SECRET_KEY (and USE_SUPABASE=False for local work)
USE_SUPABASE=False python manage.py migrate
USE_SUPABASE=False python manage.py createsuperuser      # optional, for /admin/
USE_SUPABASE=False python manage.py runserver            # http://127.0.0.1:8000

# Frontend (second terminal)
cd frontend
npm install
echo "NEXT_PUBLIC_API_URL=http://127.0.0.1:8000" > .env.local   # if not present
npm run dev                                               # http://localhost:3000
```

PowerShell: set the variable first — `$env:USE_SUPABASE="False"` — then run the command.

## Testing on a phone over Wi-Fi

```bash
USE_SUPABASE=False python manage.py runserver 0.0.0.0:8000
npm run dev -- --hostname 0.0.0.0
```
Then add your LAN IP to `ALLOWED_HOSTS` (env or default list), `CORS_ALLOWED_ORIGINS` (`http://<ip>:3000`), `allowedDevOrigins` in `next.config.ts`, and point `NEXT_PUBLIC_API_URL` at `http://<ip>:8000`.

## Backend — everyday

| Task | Command |
|---|---|
| Run tests (safe) | `USE_SUPABASE=False python manage.py test accounts` |
| One test class | `USE_SUPABASE=False python manage.py test accounts.tests.ProfileBalanceTests` |
| Verbose test list | `… test accounts -v 2` |
| New migration after editing models | `USE_SUPABASE=False python manage.py makemigrations` |
| Check for missing migrations | `USE_SUPABASE=False python manage.py makemigrations --check --dry-run` |
| SQL of a migration | `USE_SUPABASE=False python manage.py sqlmigrate accounts 0007` |
| Migration status | `python manage.py showmigrations accounts` |
| Apply migrations | `python manage.py migrate` (**check which database!**) |
| Django shell | `USE_SUPABASE=False python manage.py shell` |
| Deployment checks | `DEBUG=False USE_SUPABASE=False python manage.py check --deploy` |
| Collect static files | `python manage.py collectstatic --noinput` |
| Remove expired JWT records | `python manage.py flushexpiredtokens` |
| Generate a secret key | `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"` |
| Production-like server locally | `gunicorn backend.wsgi:application --bind 127.0.0.1:8000` |

## Frontend — everyday

| Task | Command |
|---|---|
| Dev server | `npm run dev` |
| Type check | `npx tsc --noEmit` (add `--incremental false` to avoid writing `tsconfig.tsbuildinfo`) |
| Lint | `npm run lint` |
| Production build (also regenerates `public/sw.js`) | `npm run build` |
| Serve the production build | `npm run start` |

## Git — studying the history

| Task | Command |
|---|---|
| Timeline | `git log --format='%h %ad %s' --date=short --reverse` |
| Files changed by a commit | `git show --stat <hash>` |
| File at a commit | `git show <hash>:backend/accounts/views.py` |
| When code appeared | `git log -S "<text>" --oneline` |

## API by hand

See [12_TESTING_AND_DEBUGGING/03_API_TESTING_MANUALLY.md](../12_TESTING_AND_DEBUGGING/03_API_TESTING_MANUALLY.md).
