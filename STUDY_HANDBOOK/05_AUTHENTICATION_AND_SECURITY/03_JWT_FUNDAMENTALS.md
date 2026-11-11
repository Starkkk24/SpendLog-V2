# 03 — JWT Fundamentals

> **Module:** 05 Authentication & Security · **Read time:** 25 minutes · **Library:** djangorestframework-simplejwt 5.5.1

---

## 1. What a token is, and why SpendLog uses one

A **token** is a piece of data the server gives you after you prove who you are, which you then present on every request instead of your password. The alternative is a **session**: the server stores "session abc123 = user 1" and the browser keeps `abc123` in a cookie.

| | Session cookie | JWT bearer token (SpendLog) |
|---|---|---|
| Server stores login state | Yes (session table) | No (except the logout blacklist) |
| Sent how | Browser sends cookie automatically | JavaScript adds `Authorization: Bearer …` |
| Cross-domain (Vercel → Render) | Needs `SameSite=None; Secure`, CSRF tokens, CORS with credentials | Works with plain CORS |
| Revoke immediately | Delete the session | Hard — the token is valid until it expires |
| XSS exposure | `HttpOnly` cookies are unreadable by scripts | `localStorage` is readable by any script on the page |

## 2. JWT structure

A JSON Web Token is three Base64URL-encoded parts joined by dots:

```text
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9 . eyJ0b2tlbl90eXBlIjoiYWNjZXNzIiwiZXhwIjo… . <43 characters>
└──────────── header ───────────────┘   └─────────────── payload ─────────────┘   └ signature ┘
```

A token minted by SpendLog's code for a throwaway user during the audit decodes to (Verified (run); values illustrative):

```json
// header
{"alg": "HS256", "typ": "JWT"}

// payload of the ACCESS token
{
  "token_type": "access",
  "exp": 1762493272,      // expiry, seconds since 1970 (iat + 600)
  "iat": 1762492672,      // issued at
  "jti": "3f1c…",         // unique token id (used by the blacklist)
  "user_id": "1"          // a string in SimpleJWT 5.5
}
```

The refresh token has the same keys with `"token_type": "refresh"` and `exp = iat + 604800` (7 days).

| Claim | Meaning | Who reads it |
|---|---|---|
| `token_type` | `access` or `refresh` | SimpleJWT refuses to use one type as the other |
| `exp` | Expiry time | SimpleJWT rejects expired tokens |
| `iat` | Issued-at time | — |
| `jti` | JWT ID, unique per token | Blacklist (`OutstandingToken`/`BlacklistedToken`) |
| `user_id` | `User.id` | `JWTAuthentication` loads `User` with it |

## 3. Signing and verification

**Signing (at login):** `signature = HMAC-SHA256(SECRET_KEY, header + "." + payload)`.

**Verification (every request):** recompute the HMAC from the received header and payload with the server's `SECRET_KEY` and compare with the received signature. If someone changed `"user_id": "1"` to `"2"`, the signature no longer matches → 401.

> **The payload is NOT encrypted.** Base64URL is an encoding, not encryption — anyone holding the token can read the claims. Never put secrets in a JWT. The signature guarantees *integrity* (no tampering), not *confidentiality*.

> **Try it (milestone M4):** log in, copy the `access` value from DevTools → Application → Local Storage, and decode the middle part, for example with `python -c "import base64,json,sys; p=sys.argv[1]; print(json.loads(base64.urlsafe_b64decode(p + '=' * (-len(p) % 4))))" <payload-part>`. Do not paste real tokens into websites.

## 4. Expiry, and why there are two tokens

A stolen token works until it expires. Short expiry limits damage, but forcing users to log in every 10 minutes is unbearable. The two-token design resolves that:

| | Access token | Refresh token |
|---|---|---|
| Lifetime in SpendLog | 10 minutes | 7 days |
| Sent on | every API request | only `POST /refresh/` (and `/logout/`) |
| If stolen | useful for ≤ 10 minutes | useful for ≤ 7 days, **unless blacklisted** |
| Stored in | `localStorage["access"]` | `localStorage["refresh"]` |

## 5. Revocation limits — what logout can and cannot do

Because the server does not store access tokens, it cannot "delete" one. SpendLog's logout:

- **Does:** blacklist the refresh token. `/refresh/` then answers 401 for it (Verified (run)).
- **Does not:** invalidate the access token. It keeps working against the API until `exp` — up to 10 minutes (Verified (run): `/protected/` returned 200 with it after logout).
- **Mitigates by:** deleting both tokens from `localStorage` on the device that logged out.

Ways to get instant revocation, if ever needed: shorter access lifetime; checking a per-user "tokens valid after" timestamp in a custom authentication class; or SimpleJWT's sliding/blacklist features for access tokens (more database work per request).

## 6. Where each piece lives in SpendLog

| Concern | Location |
|---|---|
| Lifetimes | `SIMPLE_JWT` in [settings.py:18-21](../../backend/backend/settings.py#L18-L21) |
| Minting | `RefreshToken.for_user(user)` in `LoginAPI` |
| Verifying on requests | `JWTAuthentication` (DRF default authentication class) |
| Refresh endpoint | `TokenRefreshView` at `/refresh/` |
| Blacklist | `rest_framework_simplejwt.token_blacklist` app + `LogoutAPI` |
| Client storage and sending | [services/auth.ts](../../frontend/services/auth.ts), [lib/api.ts](../../frontend/lib/api.ts) |

## Check yourself
1. Name the three parts of a JWT. Which one can a user read without the secret?
2. What happens if someone edits `user_id` in their token?
3. Why does changing `SECRET_KEY` log everyone out?
4. After logout, for how long can a stolen access token still be used?

## Related chapters
- [05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md](05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md)
- [09_SECURITY_REVIEW.md](09_SECURITY_REVIEW.md)
