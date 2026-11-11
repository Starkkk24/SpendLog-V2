# 02 — Study Roadmap

> **Module:** 00 Start Here · Pair this with [LEARNING_PROGRESS.md](LEARNING_PROGRESS.md), where you record what you finish.

The handbook is large. This roadmap gives you an order that builds each idea on the one before it, plus shorter tracks for specific goals.

---

## 1. The full track (about 6 weeks at 1 hour a day)

| Week | Goal | Read | Do |
|---|---|---|---|
| **1 — Orientation & foundations** | Know what SpendLog is and the language it is written in | [01_PROJECT_OVERVIEW](01_PROJECT_OVERVIEW.md), [03_GLOSSARY](03_GLOSSARY.md), [02_SYSTEM_ARCHITECTURE/01](../02_SYSTEM_ARCHITECTURE/01_COMPLETE_SYSTEM_OVERVIEW.md), all of [03_FOUNDATION_CONCEPTS](../03_FOUNDATION_CONCEPTS/01_PYTHON_CONCEPTS_USED.md) | Milestone M1: run both apps locally |
| **2 — Backend** | Read any backend file and explain it | [04_BACKEND](../04_BACKEND/01_DJANGO_PROJECT_STRUCTURE.md) chapters 01–10, [07_DATABASE](../07_DATABASE/01_DATABASE_FILE_AND_SCHEMA_MAP.md) 01–06 | M2: run the tests; M3: call the API by hand |
| **3 — Authentication & security** | Trace a request's identity end to end | All of [05_AUTHENTICATION_AND_SECURITY](../05_AUTHENTICATION_AND_SECURITY/01_AUTHENTICATION_VS_AUTHORIZATION.md) | M4: decode a JWT; M5: watch a refresh in DevTools |
| **4 — Frontend** | Read any page and explain where its data comes from | All of [06_FRONTEND](../06_FRONTEND/01_FRONTEND_FILE_TREE.md), [08_PWA](../08_PWA/01_PWA_FUNDAMENTALS.md) | M6: watch the query cache in Devtools |
| **5 — Features** | Follow any feature from tap to database row | All of [09_FEATURE_WALKTHROUGHS](../09_FEATURE_WALKTHROUGHS/README.md), [02_SYSTEM_ARCHITECTURE](../02_SYSTEM_ARCHITECTURE/05_FRONTEND_BACKEND_CONNECTION.md) 05–08 | One practical exercise per two walkthroughs |
| **6 — Production & interviews** | Deploy, measure, test, defend | [10_OPTIMIZATION](../10_OPTIMIZATION_AND_PERFORMANCE/01_PERFORMANCE_OVERVIEW.md), [11_DEPLOYMENT](../11_DEPLOYMENT_AND_PRODUCTION/01_DEPLOYMENT_ARCHITECTURE.md), [12_TESTING](../12_TESTING_AND_DEBUGGING/01_TESTING_FUNDAMENTALS.md), [13_INTERVIEW](../13_INTERVIEW_PREPARATION/01_TWO_MINUTE_PROJECT_EXPLANATION.md) | M7–M10 |

## 2. Short tracks

### "I have an interview in 2 days"
1. [01_PROJECT_OVERVIEW.md](01_PROJECT_OVERVIEW.md)
2. [13_INTERVIEW_PREPARATION/01_TWO_MINUTE_PROJECT_EXPLANATION.md](../13_INTERVIEW_PREPARATION/01_TWO_MINUTE_PROJECT_EXPLANATION.md) and [02_PROJECT_ARCHITECTURE_EXPLANATION.md](../13_INTERVIEW_PREPARATION/02_PROJECT_ARCHITECTURE_EXPLANATION.md)
3. [05_AUTHENTICATION_AND_SECURITY/05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md](../05_AUTHENTICATION_AND_SECURITY/05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md)
4. [10_OPTIMIZATION_AND_PERFORMANCE/08_OPTIMIZATION_V1_CASE_STUDY.md](../10_OPTIMIZATION_AND_PERFORMANCE/08_OPTIMIZATION_V1_CASE_STUDY.md)
5. [09_FEATURE_WALKTHROUGHS/03_CREATE_SPLIT_TRANSACTION.md](../09_FEATURE_WALKTHROUGHS/03_CREATE_SPLIT_TRANSACTION.md)
6. [13_INTERVIEW_PREPARATION/08_PROJECT_DEFENCE_QUESTIONS.md](../13_INTERVIEW_PREPARATION/08_PROJECT_DEFENCE_QUESTIONS.md)

### "I need to change a feature today"
1. Find the feature in [09_FEATURE_WALKTHROUGHS/README.md](../09_FEATURE_WALKTHROUGHS/README.md).
2. Read its walkthrough, especially sections 5–10.
3. Check [14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md](../14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md) for traps in that area.
4. Run the tests before and after: [12_TESTING_AND_DEBUGGING/02_BACKEND_TEST_SUITE_WALKTHROUGH.md](../12_TESTING_AND_DEBUGGING/02_BACKEND_TEST_SUITE_WALKTHROUGH.md).

### "Something is broken in production"
1. [11_DEPLOYMENT_AND_PRODUCTION/09_PRODUCTION_DEBUGGING.md](../11_DEPLOYMENT_AND_PRODUCTION/09_PRODUCTION_DEBUGGING.md)
2. [12_TESTING_AND_DEBUGGING/06_COMMON_ERRORS_AND_SOLUTIONS.md](../12_TESTING_AND_DEBUGGING/06_COMMON_ERRORS_AND_SOLUTIONS.md)
3. [12_TESTING_AND_DEBUGGING/05_DEBUGGING_REQUEST_FLOWS.md](../12_TESTING_AND_DEBUGGING/05_DEBUGGING_REQUEST_FLOWS.md)

### "I have been away for months"
Follow Section 4 of [LEARNING_PROGRESS.md](LEARNING_PROGRESS.md#4-coming-back-after-time-away).

## 3. Study method that works with this handbook

1. **Read with the code open.** Click every code link. Seeing the line in its file teaches more than the excerpt.
2. **Predict before you read.** Before a "Runtime execution" section, guess what happens. Then check.
3. **Break things on a scratch branch.** Remove a `select_related`, delete a permission decorator, and run the tests. Watching what fails is the fastest way to learn why something exists.
4. **Explain out loud.** Tick a box in LEARNING_PROGRESS only when you could explain it to a friend.
5. **Revisit.** Use the spaced review schedule in LEARNING_PROGRESS §5.
