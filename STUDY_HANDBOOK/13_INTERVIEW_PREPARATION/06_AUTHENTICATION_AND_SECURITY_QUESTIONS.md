# 06 — Authentication and Security Questions

> **Module:** 13 Interview Preparation

---

### Beginner

**Q1. Authentication vs authorization in SpendLog?**
Authentication: proving who you are — password at login, JWT signature on each request. Authorization: what you may do — `IsAuthenticated`, then ownership filters (only your contacts and transactions), then the split party check.

**Q2. What is a JWT, and is its content secret?**
`header.payload.signature`, Base64URL-encoded and signed with HMAC-SHA256 using `SECRET_KEY`. The payload is readable by anyone; the signature prevents tampering. SpendLog's payload: `token_type`, `exp`, `iat`, `jti`, `user_id`.

**Q3. Why two tokens?**
The access token (10 min) is sent on every request, so it should expire quickly. The refresh token (7 days) is sent only to `/refresh/` to get new access tokens, so the user stays logged in.

**Q4. How are passwords stored?**
As PBKDF2-SHA256 hashes with a random salt, via `User.objects.create_user`. They cannot be read back.

### Intermediate

**Q5. What does logout do on the server?**
Blacklists the refresh token (a `BlacklistedToken` row); `/refresh/` then rejects it. The access token is not revoked and remains valid until it expires (≤ 10 minutes) — I verified this.

**Q6. How does SpendLog stop user B from reading user A's contact?**
Every lookup includes the owner: `get_object_or_404(Contact, id=pk, owner=request.user)`. A foreign id matches no row → 404, with exactly the same body as a non-existent id (tested).

**Q7. Is hiding pages on the frontend enough?**
No. Anyone can call the API with curl. The frontend redirects to `/login` for UX; the backend's authentication, permission and ownership checks are the security.

**Q8. Why is CSRF not a concern for SpendLog's API?**
CSRF exploits cookies sent automatically by the browser. SpendLog authenticates with an `Authorization` header that another site cannot add; DRF only enforces CSRF with session authentication, which is not configured. The admin still uses CSRF protection.

**Q9. What does CORS protect, and what doesn't it?**
It stops other websites' JavaScript from reading API responses in users' browsers. It does not protect the API from direct calls — the JWT does.

### Advanced

**Q10. Biggest security risks in SpendLog, and fixes?**
(1) Tokens in `localStorage` (XSS) → `HttpOnly` refresh cookie, access token in memory. (2) No login throttling → DRF throttles on `/login/`. (3) `DEBUG` defaults to `True` → default to `False`. (4) Weak passwords accepted → `validate_password()`. (5) Missing HTTPS hardening settings (`check --deploy` warns W004/W008/W012/W016). (6) Old dev `SECRET_KEY` in git history → ensure production uses a new key.

**Q11. How would you implement immediate logout everywhere?**
Store a per-user `tokens_valid_after` timestamp; a custom authentication class rejects tokens with `iat` earlier than it; logout sets it to now. Cost: one extra lookup per request (or cache it).

**Q12. Why can a stale token break `/login/` even though it's public?**
`JWTAuthentication` runs on every view, including `AllowAny` ones; an invalid header raises 401 before the view runs. Fix: `authentication_classes = []` on `LoginAPI` and `SignupAPI`.

**Q13. How would you add rotation, and what would change?**
Set `ROTATE_REFRESH_TOKENS = True` and `BLACKLIST_AFTER_ROTATION = True`. `/refresh/` would return a new refresh token (the interceptor already stores it if present), and stolen refresh tokens would stop working after the next legitimate refresh.

## Related chapters
- [05_AUTHENTICATION_AND_SECURITY](../05_AUTHENTICATION_AND_SECURITY/01_AUTHENTICATION_VS_AUTHORIZATION.md)
- [05_AUTHENTICATION_AND_SECURITY/09_SECURITY_REVIEW.md](../05_AUTHENTICATION_AND_SECURITY/09_SECURITY_REVIEW.md)
