# 01 — The Two-Minute Project Explanation

> **Module:** 13 Interview Preparation · Practise this out loud until it takes under two minutes (milestone M10). Every claim below is verified elsewhere in the handbook.

---

## 1. The script

> **What it is.** SpendLog is a mobile-first web app I built for tracking shared expenses and personal loans with the people I know — who paid, who shared the bill, and how much each person still owes.
>
> **How it's built.** It's a Next.js and TypeScript frontend on Vercel talking to a Django REST Framework API on Render, with PostgreSQL hosted on Supabase. Authentication is JWT with SimpleJWT: ten-minute access tokens, seven-day refresh tokens, silent refresh in an Axios interceptor, and logout that blacklists the refresh token.
>
> **The core model.** A transaction is the money event — total, note, date and exactly one payer, which is either me or one of my contacts. Splits are each participant's share, and each split stores a *settled amount*, so partial repayments work. Balances are never stored — they're computed from the unsettled parts of splits plus direct lend/borrow entries.
>
> **The interesting parts.** The serializer enforces the business rules — exactly one payer, only my own contacts, no duplicate participants, the payer must take part, and the shares must sum exactly to the total using Decimals. Transaction and splits are written atomically. Editing is settlement-aware: once anyone other than the payer has repaid something, the total and payer are locked. Every query is scoped to the logged-in user, and the tests check that another user's contact returns the same 404 as a contact that doesn't exist.
>
> **Performance.** After deploying, I fixed N+1 query problems with `select_related` and `prefetch_related`. On the same test data the transaction list went from 202 queries to 4, and the contact balance from 109 to 3. I locked that in with query-count tests, and added TanStack Query caching on the frontend.
>
> **Extras.** It's an installable PWA with an offline page, and you can share a statement with a contact as a WhatsApp-formatted table or a PNG image.

## 2. The 30-second version

> SpendLog is a split-expense and loan tracker: Next.js frontend, Django REST API, Postgres on Supabase, JWT auth. Transactions have splits with a settled amount, so balances per person come from what's still unpaid. The backend validates the rules and scopes every query to the user; I cut the main list from 4 queries per transaction to 4 in total with `select_related`/`prefetch_related` and pinned it with tests.

## 3. Numbers to have ready

| Fact | Value |
|---|---|
| Stack | Next.js 16, React 19, TypeScript, Tailwind 4, Axios, TanStack Query 5 · Django 6, DRF 3.17, SimpleJWT 5.5 · PostgreSQL (Supabase), SQLite locally |
| Models | `Contact`, `Transaction`, `TransactionSplit`, `IndividualTransaction` + Django `User` |
| Endpoints | 19 API routes |
| Tests | 36 backend API tests |
| Token lifetimes | access 10 min, refresh 7 days |
| Query counts (local, same data) | list 202 → 4, balance 109 → 3, profile 164 → 2 |
| Development | 61 commits, April–November 2026 |

## 4. Be honest about the limits

Interviewers trust candidates who know their weak spots. Have these ready:

- No production latency measurements yet — the numbers are query counts measured locally.
- Tokens live in `localStorage`; an `HttpOnly` cookie for the refresh token would be safer against XSS.
- A few edge cases return 500 instead of 400 (duplicate contact name, bad decimal), and two edit paths can break the "splits sum to total" invariant through the API — I documented them and know how to fix them.
- No frontend tests or CI yet.

## Related chapters
- [02_PROJECT_ARCHITECTURE_EXPLANATION.md](02_PROJECT_ARCHITECTURE_EXPLANATION.md)
- [08_PROJECT_DEFENCE_QUESTIONS.md](08_PROJECT_DEFENCE_QUESTIONS.md)
