# 01 — Project Overview

> **Module:** 00 Start Here · **Read time:** 15 minutes · **Source files:** whole repository (see [PROJECT_INVENTORY.md](PROJECT_INVENTORY.md))

---

## 1. SpendLog in two sentences

SpendLog is a mobile-first web app for recording shared expenses and personal loans with the people you know, and for tracking **who owes whom and how much is still unpaid**. You log a bill once, say who paid and who shared it, and SpendLog keeps a running balance with each person until it is settled.

## 2. The problem it solves

Without an app, splitting money looks like this: a note in a diary ("Dinner ₹900, Meghnaa and Aishwarya, I paid"), mental arithmetic for each person, and a vague memory of who paid back what. SpendLog replaces that with:

- a **record** of each money event (the transaction),
- a **breakdown** of who shares it (the splits),
- a **settlement** amount on each share (how much has been paid back so far), and
- **balances** computed from everything that is still open.

## 3. The core vocabulary

These five words appear everywhere in the code. Learn them first.

| Word | Meaning in SpendLog | Model |
|---|---|---|
| **User** | You — the person logged in. Django's built-in user. | `django.contrib.auth.models.User` |
| **Contact** | A person *you* track money with. Contacts are not users; they cannot log in. Each contact belongs to exactly one user. | `Contact` |
| **Transaction** | A group expense: a total amount, a note, a date, and exactly one payer (you **or** one of your contacts). | `Transaction` |
| **Split** | One participant's share of a transaction, plus how much of that share has been settled. | `TransactionSplit` |
| **Individual transaction** | A direct one-to-one loan with a contact: "I lent ₹500" or "I borrowed ₹200". No splitting involved. | `IndividualTransaction` |

> **Why it matters:** the README's best line still holds — *"A `Transaction` represents the money event, while `TransactionSplit` represents how that transaction is distributed among people."* Balances are built from splits and individual transactions, never from transaction totals.

### A worked example

You pay ₹450 for dinner with two contacts, split equally.

```text
Transaction  #12   total ₹450   payer = you   note "Dinner"
├── Split  you        ₹150   settled ₹150   ← the payer's own share is auto-settled
├── Split  Meghnaa    ₹150   settled ₹0     ← she owes you ₹150
└── Split  Aishwarya  ₹150   settled ₹0     ← she owes you ₹150
```

Later Meghnaa pays you ₹100. You "settle" ₹100 on her split:

```text
├── Split  Meghnaa    ₹150   settled ₹100   remaining ₹50
```

Her balance with you is now **+₹50** (positive = she owes you). If she had paid for something you shared, that would add a **negative** amount (you owe her). The contact page nets everything together.

## 4. What the user can do (verified features)

| Area | Capabilities |
|---|---|
| Account | Sign up, log in, stay logged in for up to 7 days (silent token refresh), log out |
| Contacts | Add, rename, delete (blocked if they appear in any transaction), search, sort |
| Group transactions | Create with you or a contact as payer; split equally, by amount or by percentage; calculator-style keypad; add a new contact without leaving the form; view, edit (with settlement locks), delete |
| Settlement | Settle part of a share, settle it completely, undo ("unsettle") |
| Personal loans | Record "you lent" / "you borrowed" with a contact; settle, unsettle, delete if untouched |
| Balances | Per-contact net balance with Unsettled/Settled tabs; "Settle Net Balance" in one tap; Profile page with overall balance, total lent, total borrowed, and a pending-settlements list |
| Sharing | Build a statement for a contact (status + date range) and send it to WhatsApp as a monospace table, copy it, or share it as a PNG image |
| App | Installable as a Progressive Web App, shows an offline page when there is no connection |

## 5. The architecture in one picture

```mermaid
flowchart LR
    subgraph Browser["User's phone or browser"]
        UI["Next.js pages & components<br/>(React, TypeScript, Tailwind)"]
        SVC["services/*.ts"]
        AX["lib/api.ts<br/>Axios + JWT interceptors"]
        TQ["TanStack Query cache"]
        LS[("localStorage<br/>access + refresh tokens")]
        SW["Service worker<br/>(Serwist)"]
        UI <--> TQ
        TQ --> SVC --> AX
        AX <--> LS
    end

    subgraph Vercel["Vercel"]
        NEXT["Static/JS assets of the Next.js app"]
    end

    subgraph Render["Render"]
        GUNI["Gunicorn"] --> DJ["Django + DRF<br/>accounts app"]
    end

    subgraph Supabase["Supabase"]
        PG[("PostgreSQL")]
    end

    NEXT -- "HTML/JS/CSS" --> UI
    SW -. "precached shell + /offline" .- UI
    AX -- "HTTPS JSON<br/>Authorization: Bearer" --> GUNI
    DJ -- "SQL over SSL" --> PG
```

**What to notice:**
1. The browser talks to **two** different hosts: Vercel for the app's code, Render for data. That is why CORS matters ([11_DEPLOYMENT_AND_PRODUCTION/07_CORS_ALLOWED_HOSTS_AND_CSRF.md](../11_DEPLOYMENT_AND_PRODUCTION/07_CORS_ALLOWED_HOSTS_AND_CSRF.md)).
2. All data goes through one funnel: component → service → Axios instance → Django. Nothing else talks to the backend.
3. Supabase is used **only as a PostgreSQL host**. Authentication is done entirely by Django and SimpleJWT.

## 6. The technology stack and why each piece is there

| Technology | Job in SpendLog | Why this choice (known or inferred) |
|---|---|---|
| Django | Web framework: settings, URL routing, ORM, admin, user accounts, password hashing | Batteries included — the built-in `User`, admin and migrations save a lot of work *(inferred)* |
| Django REST Framework | Turns Django views into JSON APIs; serializers validate input | Standard companion to Django for APIs |
| SimpleJWT | Issues and verifies JSON Web Tokens; blacklists refresh tokens on logout | Stateless auth that works across two domains (Vercel ↔ Render) without cookies *(inferred)* |
| PostgreSQL on Supabase | Production database | Managed Postgres with a free tier *(inferred)* |
| SQLite | Local development database | Zero setup; Django's default |
| Next.js (App Router) | Frontend framework: file-based routes, layouts, build tooling | — |
| React | UI components and state | — |
| TypeScript | Types for props, API shapes and state | Strict mode is on in `tsconfig.json` |
| Tailwind CSS v4 | Styling through utility classes and design tokens (`--sp-*`) | — |
| Axios | HTTP client with interceptors (attach token, auto-refresh) | Interceptors make the token logic live in one place |
| TanStack Query | Caches server data, tracks loading/error, refetches after changes | Added in "optimization" commits to avoid refetching on every navigation *(verified (git))* |
| Serwist | Generates the service worker for the PWA | Requires Webpack, which is why scripts use `--webpack` *(inferred)* |
| Gunicorn | Production Python web server on Render | Django's `runserver` is not for production |
| WhiteNoise | Serves Django's static files (admin CSS/JS) from Gunicorn | Render has no separate static file server |

## 7. Numbers worth remembering

| Fact | Value |
|---|---|
| Django apps | 1 (`accounts`) |
| Models | 4 custom + Django's `User` |
| API endpoints | 20 URL patterns (19 API + admin) |
| Backend tests | 36, all passing |
| Frontend routes | 12 page files (9 in active use, 3 legacy) |
| Access / refresh token lifetime | 10 minutes / 7 days |
| TanStack Query `staleTime` / `gcTime` | 2 minutes / 10 minutes |
| Queries for `GET /transactions/` | 4, constant regardless of row count (measured locally) |
| Commits / development span | 61 / 2026-04-21 → 2026-11-02 |

## 8. Where to go next

- The real build history: [01_PROJECT_EVOLUTION/01_PROJECT_TIMELINE.md](../01_PROJECT_EVOLUTION/01_PROJECT_TIMELINE.md)
- The full system diagrams: [02_SYSTEM_ARCHITECTURE/01_COMPLETE_SYSTEM_OVERVIEW.md](../02_SYSTEM_ARCHITECTURE/01_COMPLETE_SYSTEM_OVERVIEW.md)
- A study plan: [02_STUDY_ROADMAP.md](02_STUDY_ROADMAP.md)
