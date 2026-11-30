# 09 — Security Review

> **Module:** 05 Authentication & Security · **Scope:** the code at `8e648b9` plus the deployment facts visible in the repo · **Nature:** educational review; nothing was changed

A structured look at what SpendLog does well, where the risks are, and what you would do about them. Severity is a judgement for a personal-finance app with a small user base.

---

## 1. What is done well

| Practice | Where |
|---|---|
| Passwords hashed with PBKDF2-SHA256 via `create_user` | `SignupSerializer.create` |
| One generic login error ("Invalid credentials") | `LoginAPI` |
| Short-lived access tokens (10 min), refresh blacklisting on logout | `SIMPLE_JWT`, `LogoutAPI` |
| Every domain endpoint requires authentication | 15/15 views |
| Ownership enforced in queries; "not yours" = 404 with no data | views + tests |
| Client cannot set `owner` | `read_only_fields` + `save(owner=…)` |
| All foreign ids in transaction input are ownership-checked | `TransactionSerializer.validate` |
| Multi-row writes are atomic | `transaction.atomic()` |
| Money as `Decimal`, not float, in the backend | models, serializers, `Decimal(str(...))` |
| Secrets from environment variables; startup fails without `SECRET_KEY` | settings.py |
| CORS allow-list instead of allow-all (since `9f02786`) | settings.py |
| TLS required to the database | `sslmode: require` |
| The service worker never caches API responses or pages | `app/sw.ts` |
| Cache cleared on logout; full reload when a session ends | profile page, `lib/api.ts` |
| Clickjacking protection (`X-Frame-Options: DENY`) | middleware |
| ORM everywhere — no raw SQL, so no SQL injection surface | views |
| Tests that assert isolation | `ContactBalanceTests`, `ProfileBalanceTests`, validation tests |

## 2. Risks and recommendations

| # | Risk | Severity | Evidence | Recommendation |
|---|---|---|---|---|
| S1 | **Tokens in `localStorage`** — any XSS (a malicious dependency, injected script) can read and exfiltrate them | Medium | `services/auth.ts` | Keep dependencies few and updated; consider an `HttpOnly` refresh-token cookie with the access token in memory only |
| S2 | **Access token survives logout** for up to 10 min | Low | Verified (run) | Acceptable for this app; shorten lifetime if needed |
| S3 | **`DEBUG` defaults to `True`** if the env var is missing; a production `DEBUG=True` exposes stack traces and settings on errors | High *if misconfigured* | settings.py:34 | Default to `False`; set `DEBUG=True` only in local `.env`. Verify the Render dashboard value |
| S4 | **No login throttling** — unlimited password guesses | Medium | no `DEFAULT_THROTTLE_CLASSES` | DRF `AnonRateThrottle`/`ScopedRateThrottle` on `/login/` and `/signup/` |
| S5 | **Weak passwords accepted** (`"1"`), and passwords silently trimmed at signup | Medium | F5, Verified (run) | `validate_password()` in `SignupSerializer.validate`; `trim_whitespace=False` on password fields |
| S6 | **No HTTPS hardening headers** (`SECURE_PROXY_SSL_HEADER`, HSTS, secure cookies) | Low–Medium | `check --deploy` (run during the audit with `DEBUG=False`) reports `security.W004` HSTS, `W008` SSL redirect, `W012` session cookie, `W016` CSRF cookie | Add the production block below and re-run `check --deploy` |
| S7 | **Old development `SECRET_KEY` in git history** | High *if reused* | Verified (git) (`7ead30f`) | Confirm production uses a different, random key; rotating it logs everyone out once |
| S8 | **`backend/.env` points local commands at Supabase** (`USE_SUPABASE=True`) — `migrate`, `test`, shell sessions and experiments touch the remote database | Medium | Verified (code) | Keep local `.env` on SQLite; use a separate Supabase project for development if needed |
| S9 | **`JWTAuthentication` runs on login/signup** (stale header → 401) | Low (UX) | F7 | `authentication_classes = []` on those views |
| S10 | **Split endpoints reveal existence** (403 vs 404) | Low | `settle_split_view` | Return 404 for both cases |
| S11 | **500s from unhandled inputs** leak nothing (with `DEBUG=False`) but indicate missing validation | Low | F2 (F3, F4 fixed in `646b8bd`) | Validate and return 400 |
| S12 | **No request size or list size limits** | Low | — | Cap the number of splits in `TransactionSerializer.validate` |
| S13 | **Bare `except:`** in `LogoutAPI` could hide unexpected failures | Low | views.py:84 | `except TokenError:` |
| S14 | **Debug `print`** of validation errors to server logs | Low | views.py:796 | Remove or use `logging` |
| S15 | **No dependency audit in CI** (no CI at all) | Low–Medium | no workflows | `pip-audit`, `npm audit`, Dependabot |

### A production settings block *(illustrative — not SpendLog code)*

```python
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")   # Render terminates TLS
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 3600          # raise gradually once you are sure everything is HTTPS
```

## 3. Things that look risky but are fine

| Observation | Why it is fine |
|---|---|
| `CsrfViewMiddleware` is present but the API is not CSRF-protected | CSRF attacks ride on cookies the browser sends automatically. SpendLog's API uses a header the attacker's page cannot set, so CSRF does not apply. DRF only enforces CSRF with `SessionAuthentication`, which is not configured. |
| The JWT payload is readable | It contains only `user_id`, timestamps and a random id — nothing secret. |
| User ids are sequential integers | Guessing ids is useless because every lookup is scoped to the owner. |
| `ALLOWED_HOSTS` includes LAN IPs by default | Only relevant when no env var is set; production should set `ALLOWED_HOSTS` (Render's hostname is appended automatically). |

## 4. Security checklist before each deploy

- [ ] `DEBUG=False` on Render.
- [ ] `SECRET_KEY` on Render is long, random, and not the historical one.
- [ ] `ALLOWED_HOSTS` and `CORS_ALLOWED_ORIGINS` contain only real hosts.
- [ ] `python manage.py check --deploy` reviewed.
- [ ] Migrations applied to the production database.
- [ ] No new view is missing `@permission_classes([IsAuthenticated])`.
- [ ] New queries are scoped to `request.user`; a "foreign id → 404" test exists.

## Related chapters
- [11_DEPLOYMENT_AND_PRODUCTION/06_ENVIRONMENT_VARIABLES.md](../11_DEPLOYMENT_AND_PRODUCTION/06_ENVIRONMENT_VARIABLES.md)
- [14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md](../14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md)
- [13_INTERVIEW_PREPARATION/06_AUTHENTICATION_AND_SECURITY_QUESTIONS.md](../13_INTERVIEW_PREPARATION/06_AUTHENTICATION_AND_SECURITY_QUESTIONS.md)
