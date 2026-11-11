# 00 — Handbook Guide

> **Module:** 00 Start Here · **Read time:** 10 minutes · **Prerequisites:** none

This chapter explains how the handbook is organised and how to get the most out of it.

---

## 1. Who this is for

This handbook is written for SpendLog's own developer. It assumes you can read basic code in some language, but **not** that you already know how Django, DRF, JWT, Axios, TanStack Query, Next.js and PostgreSQL work together. Each concept is explained from zero the first time it appears, then shown in SpendLog's real code.

## 2. How every chapter is built

Most chapters follow the same three-layer pattern:

| Layer | Question it answers | Example |
|---|---|---|
| **A. Concept** | What is this thing and why do developers use it? | "A serializer converts between Python objects and JSON, and validates input." |
| **B. SpendLog implementation** | Where is it in this repo and how is it written? | "`TransactionSerializer` in `backend/accounts/serializers.py:81` …" |
| **C. Runtime execution** | What actually happens when the code runs? | "When `POST /transactions/` arrives, `is_valid()` calls `validate()`, which…" |

And most chapters end by answering **connection questions**:

- Who calls this?
- What does it call?
- What data goes in and comes out?
- What would break if it were missing?

## 3. Conventions

### Code links
Links like [views.py:156](../../backend/accounts/views.py#L156) open the real file. The `#L156` part jumps to that line when the repo is viewed on GitHub or in VS Code's Markdown preview. Line numbers are correct for commit `8e648b9`; they drift as code changes.

### Code excerpts
Excerpts are copied from SpendLog. Short ones are verbatim; longer ones may be **reformatted** (line breaks joined, numbered `# (1)` comments added) or **condensed** (unrelated lines dropped), and say so in their header comment. The logic is never changed. When code is *not* from SpendLog it is introduced with:

> *Illustrative example — not SpendLog code.*

### Verification labels
Inherited from [PROJECT_INVENTORY.md](PROJECT_INVENTORY.md):

- **Verified (code)** — read in the source.
- **Verified (run)** — observed by running tests or probe scripts.
- **Verified (git)** — from commit history.
- **Inferred** — reasoned, with the reasoning stated.
- **Not verifiable from repo** — lives in a hosting dashboard.

### Diagrams
Diagrams use [Mermaid](https://mermaid.js.org/), which GitHub and VS Code (with a Mermaid extension) render automatically. Each diagram is followed by a short "what to notice" explanation.

### Callouts

> **Why it matters:** the practical consequence of a concept.

> **Watch out:** a trap, edge case or known issue.

> **Try it:** a small hands-on exercise.

## 4. How the modules depend on each other

```mermaid
flowchart LR
    S[00 Start Here] --> E[01 Evolution]
    S --> A[02 Architecture]
    A --> F[03 Foundations]
    F --> B[04 Backend]
    F --> FE[06 Frontend]
    F --> D[07 Database]
    B --> AU[05 Auth & Security]
    FE --> AU
    B --> W[09 Feature Walkthroughs]
    FE --> W
    D --> W
    AU --> W
    W --> O[10 Optimization]
    W --> T[12 Testing]
    FE --> P[08 PWA]
    B --> DEP[11 Deployment]
    O --> I[13 Interview]
    T --> I
    DEP --> I
```

**What to notice:** the Foundations module (03) is the gateway. If a backend or frontend chapter feels too dense, the missing piece is almost always in 03. The feature walkthroughs (09) are where everything meets; they are the best chapters to revisit before changing a feature.

## 5. What this handbook deliberately does not do

- It does not document features that do not exist (no push notifications, no offline data entry, no Supabase Auth, no group/multi-user sharing of transactions).
- It does not fix the code. Problems found during the audit are recorded in [14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md](../14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md) as study material and a to-do list.
- It does not reproduce secrets, connection strings, or the old development `SECRET_KEY` that exists in early git history.

## 6. Keeping it accurate

When you change the code:

1. Update [PROJECT_INVENTORY.md](PROJECT_INVENTORY.md).
2. Search the handbook for the file you changed (every chapter names its source files) and update those sections.
3. Add an entry to [the changelog](../14_APPENDICES/07_DOCUMENTATION_CHANGELOG.md).

## Related chapters
- [01_PROJECT_OVERVIEW.md](01_PROJECT_OVERVIEW.md) — what SpendLog is
- [02_STUDY_ROADMAP.md](02_STUDY_ROADMAP.md) — the order to study in
- [LEARNING_PROGRESS.md](LEARNING_PROGRESS.md) — track your progress
