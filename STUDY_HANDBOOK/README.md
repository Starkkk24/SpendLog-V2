# SpendLog Study Handbook

A repository-specific study guide that turns the SpendLog codebase into a course: what every part does, why it exists, how the parts connect, and how to debug, extend and explain it.

> **Audited against commit `8e648b9` (2026-11-02). Handbook generated 2026-11-07.**
> If `git log` shows newer commits, the handbook may be behind. Check [the changelog](14_APPENDICES/07_DOCUMENTATION_CHANGELOG.md).

---

## Start here

| If you want to… | Open |
|---|---|
| Understand how this handbook works | [00_START_HERE/00_HANDBOOK_GUIDE.md](00_START_HERE/00_HANDBOOK_GUIDE.md) |
| Get the 10-minute picture of SpendLog | [00_START_HERE/01_PROJECT_OVERVIEW.md](00_START_HERE/01_PROJECT_OVERVIEW.md) |
| Follow a study plan | [00_START_HERE/02_STUDY_ROADMAP.md](00_START_HERE/02_STUDY_ROADMAP.md) |
| Look up a term | [00_START_HERE/03_GLOSSARY.md](00_START_HERE/03_GLOSSARY.md) |
| Prepare for an interview tomorrow | [13_INTERVIEW_PREPARATION/01_TWO_MINUTE_PROJECT_EXPLANATION.md](13_INTERVIEW_PREPARATION/01_TWO_MINUTE_PROJECT_EXPLANATION.md) |

## The two control files

| File | Role |
|---|---|
| **[PROJECT_INVENTORY.md](00_START_HERE/PROJECT_INVENTORY.md)** | The verified fact base: technologies, endpoints, models, services, query keys, tests, deployment facts and known issues, each labelled with how it was verified. Every chapter is written from it. Update it first when the code changes. |
| **[LEARNING_PROGRESS.md](00_START_HERE/LEARNING_PROGRESS.md)** | Your personal tracker: confidence scores per module, "can I explain…" checklists, practical milestones, a comeback routine and a session log. |

## Modules

| # | Module | What you learn |
|---|---|---|
| 00 | [Start Here](00_START_HERE/00_HANDBOOK_GUIDE.md) | Orientation, overview, roadmap, glossary, the two control files |
| 01 | [Project Evolution](01_PROJECT_EVOLUTION/01_PROJECT_TIMELINE.md) | How SpendLog was actually built, reconstructed from 61 commits |
| 02 | [System Architecture](02_SYSTEM_ARCHITECTURE/01_COMPLETE_SYSTEM_OVERVIEW.md) | The whole system: diagrams, file tree, request lifecycle, data flow, decisions |
| 03 | [Foundation Concepts](03_FOUNDATION_CONCEPTS/01_PYTHON_CONCEPTS_USED.md) | Python, Django, DRF, HTTP/REST, JS/TS/React, Next.js and database basics, all shown with SpendLog code |
| 04 | [Backend](04_BACKEND/01_DJANGO_PROJECT_STRUCTURE.md) | Settings, URLs, views, serializers, models, validation, every backend function |
| 05 | [Authentication & Security](05_AUTHENTICATION_AND_SECURITY/01_AUTHENTICATION_VS_AUTHORIZATION.md) | JWT, login/signup, refresh, logout, backend vs frontend protection, data isolation, security review |
| 06 | [Frontend](06_FRONTEND/01_FRONTEND_FILE_TREE.md) | App Router, components, services, Axios interceptors, TanStack Query, forms, errors |
| 07 | [Database](07_DATABASE/01_DATABASE_FILE_AND_SCHEMA_MAP.md) | ER diagram, relationships, constraints, ORM→SQL, migrations, SQLite vs Supabase PostgreSQL |
| 08 | [PWA](08_PWA/01_PWA_FUNDAMENTALS.md) | Manifest, Serwist service worker, what is and is not cached |
| 09 | [Feature Walkthroughs](09_FEATURE_WALKTHROUGHS/README.md) | Eleven features traced from button click to database row and back |
| 10 | [Optimization & Performance](10_OPTIMIZATION_AND_PERFORMANCE/01_PERFORMANCE_OVERVIEW.md) | N+1, `select_related`/`prefetch_related`, cache tuning, latency, the "optimization v1" case study with measured query counts |
| 11 | [Deployment & Production](11_DEPLOYMENT_AND_PRODUCTION/01_DEPLOYMENT_ARCHITECTURE.md) | Vercel, Render, Supabase, environment variables, CORS, Gunicorn, WhiteNoise, production debugging |
| 12 | [Testing & Debugging](12_TESTING_AND_DEBUGGING/01_TESTING_FUNDAMENTALS.md) | The 36-test suite explained, safe test database setup, manual API testing, common errors |
| 13 | [Interview Preparation](13_INTERVIEW_PREPARATION/01_TWO_MINUTE_PROJECT_EXPLANATION.md) | Scripts and question banks grounded in the real code |
| 14 | [Appendices](14_APPENDICES/01_API_ENDPOINT_REFERENCE.md) | Endpoint reference, dependencies, commands, imports/decorators, snippets, known issues, changelog |


## Full table of contents

Every chapter, in study order. (Generated from the folder structure; update it when you add a chapter.)

**00_START_HERE**

- [00 — Handbook Guide](00_START_HERE/00_HANDBOOK_GUIDE.md)
- [01 — Project Overview](00_START_HERE/01_PROJECT_OVERVIEW.md)
- [02 — Study Roadmap](00_START_HERE/02_STUDY_ROADMAP.md)
- [03 — Glossary](00_START_HERE/03_GLOSSARY.md)
- [LEARNING_PROGRESS — Your Study Tracker](00_START_HERE/LEARNING_PROGRESS.md)
- [PROJECT_INVENTORY — Verified Implementation Inventory](00_START_HERE/PROJECT_INVENTORY.md)

**01_PROJECT_EVOLUTION**

- [01 — Project Timeline](01_PROJECT_EVOLUTION/01_PROJECT_TIMELINE.md)
- [Phase 1 — Foundations and Authentication (2026-04-21 → 2026-05-04)](01_PROJECT_EVOLUTION/02_PHASE_01_FOUNDATIONS_AND_AUTH.md)
- [Phase 2 — Data Model and Contacts (2026-07-27 → 2026-08-28)](01_PROJECT_EVOLUTION/03_PHASE_02_DATA_MODEL_AND_CONTACTS.md)
- [Phase 3 — Transactions, Balances and Settlement (2026-09-30 → 2026-10-09)](01_PROJECT_EVOLUTION/04_PHASE_03_TRANSACTIONS_AND_SETTLEMENT.md)
- [Phase 4 — Polish, PWA and First Deployment (2026-10-13 → 2026-10-19)](01_PROJECT_EVOLUTION/05_PHASE_04_UI_PWA_AND_DEPLOYMENT.md)
- [Phase 5 — Optimization (2026-10-28 → 2026-10-29)](01_PROJECT_EVOLUTION/06_PHASE_05_OPTIMIZATION.md)
- [Phase 6 — Sharing, Settle-All and Session Hardening (2026-11-01 → 2026-11-02)](01_PROJECT_EVOLUTION/07_PHASE_06_SHARING_AND_SESSION_HARDENING.md)

**02_SYSTEM_ARCHITECTURE**

- [01 — Complete System Overview](02_SYSTEM_ARCHITECTURE/01_COMPLETE_SYSTEM_OVERVIEW.md)
- [02 — Complete Repository File Tree](02_SYSTEM_ARCHITECTURE/02_COMPLETE_REPOSITORY_FILE_TREE.md)
- [03 — Frontend Architecture](02_SYSTEM_ARCHITECTURE/03_FRONTEND_ARCHITECTURE.md)
- [04 — Backend Architecture](02_SYSTEM_ARCHITECTURE/04_BACKEND_ARCHITECTURE.md)
- [05 — Frontend ↔ Backend Connection Map](02_SYSTEM_ARCHITECTURE/05_FRONTEND_BACKEND_CONNECTION.md)
- [06 — Request-Response Lifecycle](02_SYSTEM_ARCHITECTURE/06_REQUEST_RESPONSE_LIFECYCLE.md)
- [07 — Data Flow Architecture](02_SYSTEM_ARCHITECTURE/07_DATA_FLOW_ARCHITECTURE.md)
- [08 — Architectural Decisions](02_SYSTEM_ARCHITECTURE/08_ARCHITECTURAL_DECISIONS.md)

**03_FOUNDATION_CONCEPTS**

- [01 — Python Concepts Used in SpendLog](03_FOUNDATION_CONCEPTS/01_PYTHON_CONCEPTS_USED.md)
- [02 — Django Fundamentals](03_FOUNDATION_CONCEPTS/02_DJANGO_FUNDAMENTALS.md)
- [03 — Django REST Framework Fundamentals](03_FOUNDATION_CONCEPTS/03_DRF_FUNDAMENTALS.md)
- [04 — HTTP and REST API Fundamentals](03_FOUNDATION_CONCEPTS/04_HTTP_AND_REST_API_FUNDAMENTALS.md)
- [05 — JavaScript, TypeScript and React](03_FOUNDATION_CONCEPTS/05_JAVASCRIPT_TYPESCRIPT_AND_REACT.md)
- [06 — Next.js Fundamentals](03_FOUNDATION_CONCEPTS/06_NEXTJS_FUNDAMENTALS.md)
- [07 — Database Fundamentals](03_FOUNDATION_CONCEPTS/07_DATABASE_FUNDAMENTALS.md)

**04_BACKEND**

- [01 — Django Project Structure](04_BACKEND/01_DJANGO_PROJECT_STRUCTURE.md)
- [02 — Settings and Middleware](04_BACKEND/02_SETTINGS_AND_MIDDLEWARE.md)
- [03 — URLs and Routing](04_BACKEND/03_URLS_AND_ROUTING.md)
- [04 — Function-Based Views](04_BACKEND/04_FUNCTION_BASED_VIEWS.md)
- [05 — Class-Based Views and `APIView`](04_BACKEND/05_CLASS_BASED_VIEWS_AND_APIVIEW.md)
- [06 — Serializers](04_BACKEND/06_SERIALIZERS.md)
- [07 — Validation and Save Lifecycle (`TransactionSerializer`)](04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md)
- [08 — Models and the ORM](04_BACKEND/08_MODELS_AND_ORM.md)
- [09 — Request and Response Handling](04_BACKEND/09_REQUEST_RESPONSE_HANDLING.md)
- [10 — Backend Function Reference](04_BACKEND/10_BACKEND_FUNCTION_REFERENCE.md)

**05_AUTHENTICATION_AND_SECURITY**

- [01 — Authentication vs Authorization](05_AUTHENTICATION_AND_SECURITY/01_AUTHENTICATION_VS_AUTHORIZATION.md)
- [02 — Django's User and Account System](05_AUTHENTICATION_AND_SECURITY/02_DJANGO_USER_AND_ACCOUNT_SYSTEM.md)
- [03 — JWT Fundamentals](05_AUTHENTICATION_AND_SECURITY/03_JWT_FUNDAMENTALS.md)
- [04 — Login and Signup Implementation](05_AUTHENTICATION_AND_SECURITY/04_LOGIN_AND_SIGNUP_IMPLEMENTATION.md)
- [05 — Token Lifecycle: Refresh and Logout](05_AUTHENTICATION_AND_SECURITY/05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md)
- [06 — Backend API Protection (DRF Authentication and Permissions)](05_AUTHENTICATION_AND_SECURITY/06_BACKEND_API_PROTECTION.md)
- [07 — Frontend Route Protection](05_AUTHENTICATION_AND_SECURITY/07_FRONTEND_ROUTE_PROTECTION.md)
- [08 — User Ownership and Data Isolation](05_AUTHENTICATION_AND_SECURITY/08_USER_OWNERSHIP_AND_DATA_ISOLATION.md)
- [09 — Security Review](05_AUTHENTICATION_AND_SECURITY/09_SECURITY_REVIEW.md)

**06_FRONTEND**

- [01 — Frontend File Tree and Responsibilities](06_FRONTEND/01_FRONTEND_FILE_TREE.md)
- [02 — The Next.js App Router in SpendLog](06_FRONTEND/02_NEXTJS_APP_ROUTER.md)
- [03 — Components, State, Props and Hooks](06_FRONTEND/03_COMPONENTS_STATE_PROPS_AND_HOOKS.md)
- [04 — Services and API Abstraction](06_FRONTEND/04_SERVICES_AND_API_ABSTRACTION.md)
- [05 — The Axios Client and Its Interceptors](06_FRONTEND/05_AXIOS_CLIENT_AND_INTERCEPTORS.md)
- [06 — TanStack Query and the Cache](06_FRONTEND/06_TANSTACK_QUERY_AND_CACHE.md)
- [07 — Forms and Client-Side Validation](06_FRONTEND/07_FORMS_AND_VALIDATION.md)
- [08 — Error Handling](06_FRONTEND/08_ERROR_HANDLING.md)
- [09 — Frontend Function Reference](06_FRONTEND/09_FRONTEND_FUNCTION_REFERENCE.md)

**07_DATABASE**

- [01 — Database File and Schema Map](07_DATABASE/01_DATABASE_FILE_AND_SCHEMA_MAP.md)
- [02 — SpendLog ER Diagram](07_DATABASE/02_SPENDLOG_ER_DIAGRAM.md)
- [03 — Tables, Fields and Relationships](07_DATABASE/03_TABLES_FIELDS_AND_RELATIONSHIPS.md)
- [04 — Keys, Constraints and Deletion Rules](07_DATABASE/04_KEYS_CONSTRAINTS_AND_ON_DELETE.md)
- [05 — Django ORM and the SQL It Produces](07_DATABASE/05_DJANGO_ORM_AND_SQL.md)
- [06 — Migrations](07_DATABASE/06_MIGRATIONS.md)
- [07 — SQLite, PostgreSQL and Supabase](07_DATABASE/07_SQLITE_POSTGRESQL_AND_SUPABASE.md)
- [08 — Database Connections and Latency](07_DATABASE/08_DATABASE_CONNECTION_AND_LATENCY.md)

**08_PWA**

- [01 — PWA Fundamentals](08_PWA/01_PWA_FUNDAMENTALS.md)
- [02 — SpendLog's PWA Implementation](08_PWA/02_SPENDLOG_PWA_IMPLEMENTATION.md)
- [03 — Caching, Offline Behaviour and Updates](08_PWA/03_CACHING_OFFLINE_AND_UPDATES.md)

**09_FEATURE_WALKTHROUGHS**

- [09 — Feature Walkthroughs](09_FEATURE_WALKTHROUGHS/README.md)
- [Feature 01 — Authentication Session (Sign up, Log in, Stay logged in, Log out)](09_FEATURE_WALKTHROUGHS/01_AUTHENTICATION_SESSION.md)
- [Feature 02 — Contact Management](09_FEATURE_WALKTHROUGHS/02_CONTACT_MANAGEMENT.md)
- [Feature 03 — Create a Split Transaction](09_FEATURE_WALKTHROUGHS/03_CREATE_SPLIT_TRANSACTION.md)
- [Feature 04 — View, Search and Sort Transactions](09_FEATURE_WALKTHROUGHS/04_VIEW_SEARCH_AND_SORT_TRANSACTIONS.md)
- [Feature 05 — Edit and Delete a Transaction](09_FEATURE_WALKTHROUGHS/05_EDIT_AND_DELETE_TRANSACTION.md)
- [Feature 06 — Settle a Split (Partial, Complete, Undo)](09_FEATURE_WALKTHROUGHS/06_SETTLE_A_SPLIT.md)
- [Feature 07 — Individual Lend / Borrow](09_FEATURE_WALKTHROUGHS/07_INDIVIDUAL_LEND_BORROW.md)
- [Feature 08 — Contact Balance and Ledger](09_FEATURE_WALKTHROUGHS/08_CONTACT_BALANCE_AND_LEDGER.md)
- [Feature 09 — Settle Net Balance (Settle Everything with a Contact)](09_FEATURE_WALKTHROUGHS/09_SETTLE_NET_BALANCE.md)
- [Feature 10 — Profile Balance and Pending Settlements](09_FEATURE_WALKTHROUGHS/10_PROFILE_BALANCE_AND_PENDING_SETTLEMENTS.md)
- [Feature 11 — Share a Statement (WhatsApp Text, Copy, PNG Image)](09_FEATURE_WALKTHROUGHS/11_SHARE_STATEMENT.md)

**10_OPTIMIZATION_AND_PERFORMANCE**

- [01 — Performance Overview](10_OPTIMIZATION_AND_PERFORMANCE/01_PERFORMANCE_OVERVIEW.md)
- [02 — The N+1 Query Problem](10_OPTIMIZATION_AND_PERFORMANCE/02_N_PLUS_ONE_QUERY_PROBLEM.md)
- [03 — `select_related` and `prefetch_related`](10_OPTIMIZATION_AND_PERFORMANCE/03_SELECT_RELATED_AND_PREFETCH_RELATED.md)
- [04 — Query Optimization in SpendLog, Endpoint by Endpoint](10_OPTIMIZATION_AND_PERFORMANCE/04_QUERY_OPTIMIZATION_IN_SPENDLOG.md)
- [05 — Frontend Cache Optimization](10_OPTIMIZATION_AND_PERFORMANCE/05_FRONTEND_CACHE_OPTIMIZATION.md)
- [06 — API Latency and Database Latency](10_OPTIMIZATION_AND_PERFORMANCE/06_API_LATENCY_AND_DATABASE_LATENCY.md)
- [07 — Measuring Queries and Timing](10_OPTIMIZATION_AND_PERFORMANCE/07_MEASURING_QUERIES_AND_TIMING.md)
- [08 — Case Study: "Optimization v1" (2026-10-28 → 2026-10-29)](10_OPTIMIZATION_AND_PERFORMANCE/08_OPTIMIZATION_V1_CASE_STUDY.md)

**11_DEPLOYMENT_AND_PRODUCTION**

- [01 — Deployment Architecture](11_DEPLOYMENT_AND_PRODUCTION/01_DEPLOYMENT_ARCHITECTURE.md)
- [02 — Git and GitHub Workflow](11_DEPLOYMENT_AND_PRODUCTION/02_GIT_AND_GITHUB_WORKFLOW.md)
- [03 — Vercel Frontend Deployment](11_DEPLOYMENT_AND_PRODUCTION/03_VERCEL_FRONTEND_DEPLOYMENT.md)
- [04 — Render Backend Deployment](11_DEPLOYMENT_AND_PRODUCTION/04_RENDER_BACKEND_DEPLOYMENT.md)
- [05 — Supabase as the Production Database](11_DEPLOYMENT_AND_PRODUCTION/05_SUPABASE_PRODUCTION_DATABASE.md)
- [06 — Environment Variables](11_DEPLOYMENT_AND_PRODUCTION/06_ENVIRONMENT_VARIABLES.md)
- [07 — CORS, ALLOWED_HOSTS and CSRF](11_DEPLOYMENT_AND_PRODUCTION/07_CORS_ALLOWED_HOSTS_AND_CSRF.md)
- [08 — Gunicorn and WhiteNoise](11_DEPLOYMENT_AND_PRODUCTION/08_GUNICORN_AND_WHITENOISE.md)
- [09 — Production Debugging](11_DEPLOYMENT_AND_PRODUCTION/09_PRODUCTION_DEBUGGING.md)
- [10 — The Complete Deployment Lifecycle](11_DEPLOYMENT_AND_PRODUCTION/10_COMPLETE_DEPLOYMENT_LIFECYCLE.md)

**12_TESTING_AND_DEBUGGING**

- [01 — Testing Fundamentals](12_TESTING_AND_DEBUGGING/01_TESTING_FUNDAMENTALS.md)
- [02 — Backend Test Suite Walkthrough](12_TESTING_AND_DEBUGGING/02_BACKEND_TEST_SUITE_WALKTHROUGH.md)
- [03 — Testing the API Manually (curl, HTTPie, Postman)](12_TESTING_AND_DEBUGGING/03_API_TESTING_MANUALLY.md)
- [04 — The Test Database and Test Isolation](12_TESTING_AND_DEBUGGING/04_TEST_DATABASE_AND_ISOLATION.md)
- [05 — Debugging Request Flows](12_TESTING_AND_DEBUGGING/05_DEBUGGING_REQUEST_FLOWS.md)
- [06 — Common Errors and Solutions](12_TESTING_AND_DEBUGGING/06_COMMON_ERRORS_AND_SOLUTIONS.md)

**13_INTERVIEW_PREPARATION**

- [01 — The Two-Minute Project Explanation](13_INTERVIEW_PREPARATION/01_TWO_MINUTE_PROJECT_EXPLANATION.md)
- [02 — Explaining the Architecture (whiteboard version)](13_INTERVIEW_PREPARATION/02_PROJECT_ARCHITECTURE_EXPLANATION.md)
- [03 — Backend Questions (Django / DRF)](13_INTERVIEW_PREPARATION/03_BACKEND_QUESTIONS.md)
- [04 — Frontend Questions (Next.js / React / Axios / TanStack Query)](13_INTERVIEW_PREPARATION/04_FRONTEND_QUESTIONS.md)
- [05 — Database Questions](13_INTERVIEW_PREPARATION/05_DATABASE_QUESTIONS.md)
- [06 — Authentication and Security Questions](13_INTERVIEW_PREPARATION/06_AUTHENTICATION_AND_SECURITY_QUESTIONS.md)
- [07 — Optimization Questions](13_INTERVIEW_PREPARATION/07_OPTIMIZATION_QUESTIONS.md)
- [08 — Project Defence Questions](13_INTERVIEW_PREPARATION/08_PROJECT_DEFENCE_QUESTIONS.md)

**14_APPENDICES**

- [Appendix 01 — API Endpoint Reference](14_APPENDICES/01_API_ENDPOINT_REFERENCE.md)
- [Appendix 02 — Dependencies and Packages](14_APPENDICES/02_DEPENDENCIES_AND_PACKAGES.md)
- [Appendix 03 — Command Reference](14_APPENDICES/03_COMMAND_REFERENCE.md)
- [Appendix 04 — Imports and Decorators Reference](14_APPENDICES/04_IMPORTS_AND_DECORATORS_REFERENCE.md)
- [Appendix 05 — Reusable Code Patterns from SpendLog](14_APPENDICES/05_CODE_SNIPPETS.md)
- [Appendix 06 — Known Issues and Observations](14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md)
- [Appendix 07 — Documentation Changelog](14_APPENDICES/07_DOCUMENTATION_CHANGELOG.md)

## Ground rules this handbook follows

1. **The source code is the source of truth.** Every claim about SpendLog points at a file and, where useful, a line.
2. **Verified vs inferred is always labelled.** "Inferred" means a reasoned guess; "Not verifiable from repo" means it lives in a dashboard.
3. **No invented numbers.** The only performance figures are query counts measured during the audit on a local SQLite database, and they are labelled as such.
4. **Illustrative code is labelled.** Any code that is *not* from SpendLog is marked *Illustrative example*.
5. **No secrets.** Environment variable *names* appear; values never do.
6. **Documentation only.** Creating this handbook changed no application file.
