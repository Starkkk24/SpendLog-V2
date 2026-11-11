# Feature 01 — Authentication Session (Sign up, Log in, Stay logged in, Log out)

> **Source files:** [signup/page.tsx](../../frontend/app/%28auth%29/signup/page.tsx), [login/page.tsx](../../frontend/app/%28auth%29/login/page.tsx), [app/page.tsx](../../frontend/app/page.tsx), [services/auth.ts](../../frontend/services/auth.ts), [lib/api.ts](../../frontend/lib/api.ts), [profile/page.tsx](../../frontend/app/%28main%29/profile/page.tsx), [views.py:28-85](../../backend/accounts/views.py#L28-L85), [serializers.py:7-31](../../backend/accounts/serializers.py#L7-L31) · Deep dives: [05_AUTHENTICATION_AND_SECURITY](../05_AUTHENTICATION_AND_SECURITY/01_AUTHENTICATION_VS_AUTHORIZATION.md)

## 1. Feature overview
Users create an account with a username and password, log in to receive a JWT pair, stay signed in for up to 7 days through silent access-token refresh, and log out, which blacklists the refresh token and clears local data.

## 2. User perspective
1. Landing page: **Login** / **Create account** (skipped automatically if a token is stored).
2. Sign up: username, password, confirm → "Account created successfully!" → login page. Errors appear under the fields.
3. Log in → lands on **Transactions**.
4. Uses the app; never sees token expiry while the refresh token is valid.
5. Profile → **Logout** → login page.

## 3. Why the feature exists
All data is personal; every endpoint needs to know *whose* contacts and balances to return. JWT bearer tokens work across the two deployment domains without cookies.

## 4. Business logic
| Rule | Where |
|---|---|
| Username unique, ≤ 150 chars, letters/digits/`@.+-_` | Django `User` + DRF |
| Passwords must match | `SignupSerializer.validate` |
| Password stored hashed | `create_user` |
| Access 10 min, refresh 7 days, no rotation | `SIMPLE_JWT` |
| On 401 → refresh once and retry | `lib/api.ts` |
| Refresh rejected (4xx) → session over | `lib/api.ts` |
| Refresh fails with 5xx/network → keep session | `lib/api.ts` |
| Logout → blacklist refresh, clear tokens and cache | `LogoutAPI`, `logout()`, `queryClient.clear()` |

## 5. Frontend implementation
| Piece | Responsibility |
|---|---|
| `SignupPage` | Form state, `signup()`, field errors |
| `LoginPage` | Form state, `login(username.trim(), password)`, navigate |
| `services/auth.ts` | API calls; **owns `localStorage` writes/clears** |
| `lib/api.ts` | Attaches tokens; refresh-and-retry; ends session |
| `Home` (`/`) | Redirect when a token exists |
| `ProfilePage.handleLogout` | Logout, clear cache, navigate |

## 6. Backend implementation
| URL | View | Notes |
|---|---|---|
| `POST /signup/` | `SignupAPI` → `SignupSerializer` | 201 / 400 |
| `POST /login/` | `LoginAPI` (`authenticate`, `RefreshToken.for_user`) | 200 / 401 |
| `POST /refresh/` | SimpleJWT `TokenRefreshView` | 200 / 401 |
| `POST /logout/` | `LogoutAPI` (`token.blacklist()`) | 200 / 400 |
| `GET /protected/` | `protected_view` | "who am I" |
| Tables | `auth_user`, `token_blacklist_outstandingtoken`, `token_blacklist_blacklistedtoken` | |

## 7. Complete connection diagram
```mermaid
flowchart LR
    SU["Signup form"] --> S1["signup()"] --> E1["POST /signup/"] --> V1["SignupAPI → SignupSerializer.create → create_user"] --> T1[("auth_user")]
    LI["Login form"] --> S2["login()"] --> E2["POST /login/"] --> V2["LoginAPI → authenticate → RefreshToken.for_user"] --> T2[("outstandingtoken")]
    S2 --> LS[("localStorage access/refresh")]
    ANY["Any page query"] --> AX["lib/api.ts"] --> LS
    AX -- "401" --> E3["POST /refresh/"] --> V3["TokenRefreshView"]
    LO["Profile Logout"] --> S3["logout()"] --> E4["POST /logout/"] --> V4["LogoutAPI → blacklist"] --> T3[("blacklistedtoken")]
    S3 --> LS
```

## 8. Detailed code walkthrough
- Login form and service, step by step: [05_AUTHENTICATION_AND_SECURITY/04_LOGIN_AND_SIGNUP_IMPLEMENTATION.md](../05_AUTHENTICATION_AND_SECURITY/04_LOGIN_AND_SIGNUP_IMPLEMENTATION.md)
- `LoginAPI`, `SignupAPI`, `LogoutAPI` line by line: [04_BACKEND/05_CLASS_BASED_VIEWS_AND_APIVIEW.md](../04_BACKEND/05_CLASS_BASED_VIEWS_AND_APIVIEW.md)
- The response interceptor, 13 annotated steps: [05_AUTHENTICATION_AND_SECURITY/05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md](../05_AUTHENTICATION_AND_SECURITY/05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md)

## 9. Data transformation
| Stage | Data |
|---|---|
| Form | `"  alice  "`, `"secret"` |
| Request | `{"username": "alice", "password": "secret"}` |
| Database (signup) | `username="alice"`, `password="pbkdf2_sha256$…$…$…"` |
| Response (login) | `{"access": "eyJ…", "refresh": "eyJ…"}` |
| Token payload | `{"token_type": "access", "exp": …, "iat": …, "jti": "…", "user_id": "1"}` |
| Every request | header `Authorization: Bearer eyJ…` |
| Django | `request.user = User(id=1)` |

## 10. Error handling
| Failure | Backend | Frontend |
|---|---|---|
| Username taken / invalid | 400 `{"username": [...]}` | Message under username |
| Passwords differ | 400 `{"password": ["Password do not match."]}` | Message under confirm |
| Wrong password | 401 `{"error": "Invalid credentials"}` | Toast — **but the interceptor reloads `/login` first (F19)** |
| Stale token on login | 401 from `JWTAuthentication` (F7) | Interceptor refreshes/retries or reloads |
| Refresh expired/blacklisted | 401 | Tokens cleared → `/login` |
| Backend asleep / offline during refresh | 5xx / network | Session kept; error states; Profile offers Logout |
| Logout request fails | — | Ignored; local logout still happens |

## 11. Important design decisions
| Decision | Rationale |
|---|---|
| JWT in `localStorage`, not cookies | *Inferred:* cross-domain deployment without CSRF/cookie setup. Trade-off: XSS exposure |
| Custom `LoginAPI` instead of SimpleJWT's `TokenObtainPairView` | *Verified (git):* the stock view is still commented out in `urls.py`. *Inferred:* to control the response shape and error message |
| Keep session on 5xx refresh failures | *Known (commit message + comment):* transient failures such as cold starts should not log users out |
| `queryClient.clear()` on logout | *Known (comment):* don't leak cached data to the next login |
| No auto-login after signup | *Inferred:* simplicity |

## 12. Interview questions
- **Beginner:** What is the difference between the access and the refresh token? Where does SpendLog store them?
- **Intermediate:** Walk through what happens when the access token expires while three queries are in flight. Why is there a shared `refreshPromise`?
- **Advanced:** Logout blacklists the refresh token but the access token still works for up to 10 minutes. How would you make logout immediate, and what would it cost?

## 13. Practical exercise
Fix F19 on a scratch branch: in `lib/api.ts`, extend the early-return guard so 401s from `/login/` (and `/signup/`) are passed straight to the caller, like `/refresh/`. Verify in the browser that a wrong password now shows the toast and keeps the typed username.

## 14. Related chapters
[05_AUTHENTICATION_AND_SECURITY/03_JWT_FUNDAMENTALS.md](../05_AUTHENTICATION_AND_SECURITY/03_JWT_FUNDAMENTALS.md) · [05_AUTHENTICATION_AND_SECURITY/07_FRONTEND_ROUTE_PROTECTION.md](../05_AUTHENTICATION_AND_SECURITY/07_FRONTEND_ROUTE_PROTECTION.md) · [06_FRONTEND/05_AXIOS_CLIENT_AND_INTERCEPTORS.md](../06_FRONTEND/05_AXIOS_CLIENT_AND_INTERCEPTORS.md)
