# 02 — Django's User and Account System

> **Module:** 05 Authentication & Security · **Source:** `django.contrib.auth` (built-in), [serializers.py:7-31](../../backend/accounts/serializers.py#L7-L31), [views.py:28-59](../../backend/accounts/views.py#L28-L59)

---

## 1. SpendLog uses Django's built-in `User`

There is no custom user model (no `AUTH_USER_MODEL` setting, no profile model). Every model points at `django.contrib.auth.models.User` directly:

```python
from django.contrib.auth.models import User
owner = models.ForeignKey(User, ...)
```

Fields of `User` that matter here:

| Field | Used by SpendLog? | Note |
|---|---|---|
| `id` | yes | The `user_id` claim in every JWT |
| `username` | yes | Login name; unique; max 150; letters, digits and `@ . + - _` only |
| `password` | yes | Stored as a hash, never plain text |
| `is_active` | indirectly | `authenticate()` refuses inactive users |
| `is_staff`, `is_superuser` | admin only | |
| `last_login` | **no** | Never updated — Verified (run): `None` after login |
| `email`, `first_name`, `last_name`, `date_joined` | no | Collected by nothing in SpendLog |

> **Design note (inferred):** referencing `User` directly works, but Django's docs recommend `settings.AUTH_USER_MODEL` (or a custom user model from day one) because switching later is painful. If SpendLog ever needs email login or extra profile fields, that is the decision to revisit.

## 2. How passwords are stored

`create_user(username, password)` runs the password through Django's hasher. Verified (run) on a throwaway user: the stored value starts with `pbkdf2_sha256` and has four `$`-separated parts:

```text
pbkdf2_sha256 $ <iterations> $ <random salt> $ <hash>
```

| Part | Purpose |
|---|---|
| Algorithm | PBKDF2 with SHA-256 — deliberately slow to make guessing expensive |
| Iterations | How many rounds (hundreds of thousands in current Django versions) |
| Salt | Random per user, so identical passwords produce different hashes |
| Hash | The result. Login re-computes it from the typed password and compares |

Nobody — including you with database access — can read users' passwords back. That is why `SignupSerializer.create()` must call `create_user()`; `User.objects.create(password=...)` would store the raw text.

## 3. `authenticate()`

```python
user = authenticate(username=username, password=password)   # LoginAPI
```

1. Asks each backend in `AUTHENTICATION_BACKENDS` (default: `ModelBackend` only).
2. `ModelBackend` loads the user by username, re-hashes the given password with the stored salt and iterations, and compares.
3. Returns the `User` if it matches **and** the user is active; otherwise `None`.

It does **not** create a session or update `last_login` — that would be `django.contrib.auth.login(request, user)`, which SpendLog does not call because it uses tokens instead of sessions.

## 4. Username rules in practice

| Input | What happens | Where |
|---|---|---|
| `"  alice  "` | Trimmed to `"alice"` | Frontend `username.trim()`; DRF `CharField` trimming; `.strip()` in `create()` |
| `"Alice"` vs `"alice"` | **Different users** (case-sensitive) | Django default |
| `"bo b!"` | 400 `"Enter a valid username. This value may contain only letters, numbers, and @/./+/-/_ characters."` | `UnicodeUsernameValidator` (Verified (run)) |
| Existing name | 400 `"A user with that username already exists."` | `UniqueValidator` (Verified (run)) |

## 5. Password rules in practice

| Rule | Enforced at signup? |
|---|---|
| Both password fields match | **Yes** — `SignupSerializer.validate` |
| `AUTH_PASSWORD_VALIDATORS` (≥ 8 chars, not common, not all digits, not similar to username) | **No** (F5) — `"1"` is accepted (Verified (run)) |
| Leading/trailing spaces preserved | **No** — DRF trims them at signup but not at login (F5) |

## 6. Where users are created

| Path | Code |
|---|---|
| App signup | `POST /signup/` → `SignupSerializer.create()` |
| Admin | `/admin/auth/user/add/` (runs password validators) |
| Command line | `python manage.py createsuperuser` |
| Tests | `User.objects.create_user("owner", password="x")` |

## Related chapters
- [04_LOGIN_AND_SIGNUP_IMPLEMENTATION.md](04_LOGIN_AND_SIGNUP_IMPLEMENTATION.md)
- [09_SECURITY_REVIEW.md](09_SECURITY_REVIEW.md)
