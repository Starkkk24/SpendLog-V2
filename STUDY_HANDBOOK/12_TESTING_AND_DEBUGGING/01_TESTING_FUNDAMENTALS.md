# 01 — Testing Fundamentals

> **Module:** 12 Testing & Debugging · **What SpendLog has:** 36 backend API tests in [backend/accounts/tests.py](../../backend/accounts/tests.py), all passing (Verified (run), 2026-11-07). **What it does not have:** frontend tests, end-to-end tests, CI.

---

## 1. Why tests matter here

SpendLog handles money. A bug that mis-signs a balance or lets one user read another's data is worse than a crash. Tests turn the rules in this handbook ("splits must sum to the total", "a stranger's contact returns 404") into code that fails loudly when someone breaks them — including you, months from now.

## 2. Kinds of tests

| Kind | Tests | SpendLog |
|---|---|---|
| **Unit** | One function in isolation | Two: `IndividualTransactionSerializer` validated directly (`test_foreign_contact_rejected_by_serializer`, `test_own_contact_validates_without_queries`) |
| **API / integration** | A real HTTP request through URLs, views, serializers, ORM, test database | **Almost all 36** |
| **Query-count / performance regression** | Number of SQL queries stays bounded | 6 tests |
| **Frontend component** | React components render and behave | None |
| **End-to-end** | A browser clicking through the real app | None |

## 3. Anatomy of a Django/DRF test

```python
# backend/accounts/tests.py:521-566 (condensed)
class TransactionCreateValidationTests(APITestCase):           # (1)

    def setUp(self):                                            # (2)
        self.user = User.objects.create_user("owner", password="x")
        self.contacts = [Contact.objects.create(owner=self.user, name=f"c{i}") for i in range(9)]
        stranger = User.objects.create_user("stranger", password="x")
        self.foreign_contact = Contact.objects.create(owner=stranger, name="foreign")
        self.client.force_authenticate(self.user)               # (3)

    def test_foreign_contact_rejected_as_payer(self):           # (4)
        response = self.client.post(                            # (5)
            "/transactions/",
            self.payload(payer_contact=self.foreign_contact, contacts=[self.foreign_contact]),
            format="json",
        )
        self.assertEqual(response.status_code, 400)             # (6)
        self.assertEqual(response.data, {"payer_contact": ["You can only use your own contacts."]})
        self.assertFalse(Transaction.objects.exists())          # (7)
```

| # | Concept |
|---|---|
| 1 | `APITestCase` (DRF, built on Django's `TestCase`): gives `self.client` (an `APIClient`) and wraps **each test in a database transaction that is rolled back** afterwards |
| 2 | `setUp` runs before **every** test method — fresh users and contacts each time |
| 3 | `force_authenticate(user)` skips JWT entirely: every request is treated as that user. Fast and focused, but it means these tests do not exercise token handling |
| 4 | Any method starting with `test_` is a test |
| 5 | A real request through Django's URL routing and DRF, without a network |
| 6 | Assertions — the test fails if any is false |
| 7 | Checking *side effects*, not just the response: nothing was written |

## 4. What to assert

| Assert | Why |
|---|---|
| Status code | The API contract (`201`, `400`, `404`) |
| Response body | Exact error messages, computed values (`Decimal("15.00")`) |
| Database state | Writes happened — or did **not** happen |
| Query count | Performance does not regress |
| Absence of data | Isolation (`assertNotIn("secret", str(response.content))`) |

> **Note:** `response.data` is the Python data **before** JSON rendering, so the tests compare against `Decimal` values even where the JSON would contain floats (see [02_SYSTEM_ARCHITECTURE/07_DATA_FLOW_ARCHITECTURE.md](../02_SYSTEM_ARCHITECTURE/07_DATA_FLOW_ARCHITECTURE.md)). To test the actual JSON, use `response.json()` or `response.content`.

## 5. Isolation

Each test starts from an empty database plus whatever `setUp` creates, and its changes are rolled back. Tests can run in any order. Details and the important `USE_SUPABASE` trap: [04_TEST_DATABASE_AND_ISOLATION.md](04_TEST_DATABASE_AND_ISOLATION.md).

## Related chapters
- [02_BACKEND_TEST_SUITE_WALKTHROUGH.md](02_BACKEND_TEST_SUITE_WALKTHROUGH.md)
- [10_OPTIMIZATION_AND_PERFORMANCE/07_MEASURING_QUERIES_AND_TIMING.md](../10_OPTIMIZATION_AND_PERFORMANCE/07_MEASURING_QUERIES_AND_TIMING.md)
