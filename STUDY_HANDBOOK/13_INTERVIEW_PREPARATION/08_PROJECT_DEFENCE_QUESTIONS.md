# 08 — Project Defence Questions

> **Module:** 13 Interview Preparation · Questions that challenge your choices. Good answers name the trade-off and what you would change. Background: [02_SYSTEM_ARCHITECTURE/08_ARCHITECTURAL_DECISIONS.md](../02_SYSTEM_ARCHITECTURE/08_ARCHITECTURAL_DECISIONS.md).
>
> The technical facts in these answers are verified; the *motivations* ("why I built it", "why Django") are suggestions inferred from the code — replace them with your real reasons.

---

**Q1. "Why build this when Splitwise exists?"**
To learn full-stack development end to end on a problem I actually have, and because SpendLog is a *personal* ledger: my contacts don't need accounts. The design choices (contacts as names, settlement amounts, statements for WhatsApp) follow from that.

**Q2. "Why Django and not Node/Express?"**
Django gave me a user model, password hashing, migrations and an admin for free, and DRF serializers are a good place for validation rules. The trade-off is two languages across the stack.

**Q3. "Why JWT instead of sessions?"**
Frontend and backend are on different domains; bearer tokens avoid cross-site cookie and CSRF configuration. The costs I accept: `localStorage` exposure to XSS, and access tokens that survive logout for up to 10 minutes. If I moved both onto one domain, I'd consider sessions or an `HttpOnly` refresh cookie.

**Q4. "Why aren't balances stored?"**
A stored balance must be updated on every create, edit, delete and settle — and can drift. Computing it is always correct, and with constant query counts it's fast enough for personal data. At large scale I'd aggregate in SQL or cache per contact.

**Q5. "Your settled amount isn't a history. Isn't that a problem?"**
It's a deliberate simplification: you know how much is repaid, not when. Unsettle resets to zero rather than undoing one payment. A `Settlement` table would give history and better undo; I'd add it if users needed an audit trail.

**Q6. "Why one Django app?"**
It started as auth and grew; at this size one app is easy to navigate. `views.py` is ~960 lines now, so splitting into `accounts` and a money app with its own URLs would be my next refactor.

**Q7. "Why function views instead of ViewSets?"**
Most endpoints aren't plain CRUD — balances, settlement actions, statements — so generic views would need many overrides. Contacts would fit a `ModelViewSet`; I'd convert that one.

**Q8. "How do you know your code is correct?"**
42 API tests cover balance rules, tab membership, isolation (including identical 404 bodies), settle-all, statements, query counts, and data-integrity regressions. When I found two bugs that broke the "splits sum to total" invariant (F1, F18), I wrote failing tests first, then fixed them; those tests check the stored rows, not just the response. Gaps I know about: auth endpoints, contact create/rename, successful settle/unsettle, and transaction delete.

**Q9. "What would break first with 1,000 users?"**
Nothing structural — data is per user and queries are bounded. Per user, large histories would make unpaginated lists and Python-side balances slower; free-tier cold starts and per-request DB connections would be the operational pain points.

**Q10. "What are you least proud of?"**
Some error paths: several failures only reach the browser console, a wrong password reloads the login page, and a few inputs cause 500s instead of 400s. I've catalogued them and the fixes are small; I'd also add CI so these get caught automatically.

**Q11. "Why is the PWA not offline-capable for data?"**
Caching financial API responses on a possibly shared device risks showing stale or someone else's balances. I chose app-shell caching plus an offline page. Offline entry would need a local queue, sync and conflict handling.

**Q12. "Why did you keep the legacy pages?"**
They were replaced by modals and are unlinked; they're harmless but add ~2,900 lines. They're on the clean-up list.

**Q13. "If you had two more weeks?"**
Fix the documented bugs with tests; CI (tests, type-check, lint, migration check); production timing and pagination; a shared API types file; HTTPS hardening settings; login throttling.

## Related chapters
- [14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md](../14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md)
- [01_TWO_MINUTE_PROJECT_EXPLANATION.md](01_TWO_MINUTE_PROJECT_EXPLANATION.md)
