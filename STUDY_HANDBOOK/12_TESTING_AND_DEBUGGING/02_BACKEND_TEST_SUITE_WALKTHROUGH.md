# 02 — Backend Test Suite Walkthrough

> **Module:** 12 Testing & Debugging · **Source:** [backend/accounts/tests.py](../../backend/accounts/tests.py) (855 lines, 42 tests) · **Last run:** 2026-12-01 — `Ran 42 tests in 30.4s — OK` (Verified (run); previous run 2026-11-07, 36 tests)

---

## 1. Running the tests safely

```bash
cd backend
source venv/bin/activate              # Windows: venv\Scripts\activate
USE_SUPABASE=False python manage.py test accounts          # all
USE_SUPABASE=False python manage.py test accounts -v 2     # list each test
USE_SUPABASE=False python manage.py test accounts.tests.ContactBalanceTests                       # one class
USE_SUPABASE=False python manage.py test accounts.tests.ContactBalanceTests.test_settle_all_clears_balance   # one test
```

> **Always prefix `USE_SUPABASE=False`** while `backend/.env` says `USE_SUPABASE=True`. Without it, Django creates the test database on the Supabase server. Why this works: `load_dotenv()` does not override variables already set in the shell. (PowerShell: `$env:USE_SUPABASE="False"; python manage.py test accounts`.)

## 2. The six test classes

### `TransactionQueryCountTests` (5 tests) — [tests.py:14](../../backend/accounts/tests.py#L14)

Helpers: `create_transaction(contact_count, payer_is_user)` builds a transaction with you + N contacts, each share 10, with the payer's own share pre-settled (you, or the first contact when `payer_is_user=False`). `count_queries(path)` runs a GET inside `CaptureQueriesContext`.

| Test | Proves |
|---|---|
| `test_list_query_count_is_constant` | 5 vs 50 transactions → same count, ≤ 4 |
| `test_detail_query_count_is_constant` | 1 vs 5 contacts → same count, ≤ 4 |
| `test_list_payload_values` | Names, `remaining_amount`, `settled` flags are right for both payer types |
| `test_patch_response_reflects_new_and_removed_splits` | PATCH response shows added splits and omits removed ones; DB has 3 splits |
| `test_create_response_includes_split_names` | 201 response has names filled in |

### `ContactBalanceTests` (19 tests) — [tests.py:161](../../backend/accounts/tests.py#L161)

The richest class. `seed_mixed()` builds alice's history:

| Item | Amount | Settled | Contributes to balance |
|---|---|---|---|
| You paid; alice's share | 30 | 10 | +20 |
| Alice paid; your share | 40 | 40 | 0 |
| Alice paid; your share | 25 | 0 | −25 |
| Lend | 50 | 20 | +30 |
| Borrow | 10 | 0 | −10 |
| Borrow | 5 | 5 | 0 |
| **Balance** | | | **+15** |

…plus "noise" for bob that must never affect alice. Tests cover: balance from remaining amounts only; tab membership (partial rows in both tabs); newest-first order; isolation from other users (including a stranger's contact also named "alice"); 404 for unknown and foreign contacts with identical bodies; settle-all (clears, leaves bob alone, 400 when nothing to settle, 404 for foreign); empty contact; constant query count; statement filters, date range bounds, bad parameters, foreign contacts.

### `TransactionCreateValidationTests` (4 tests) — [tests.py:521](../../backend/accounts/tests.py#L521)

Foreign contact rejected as payer and as participant (exact error bodies, nothing written); own contact accepted; **query cost grows by exactly one per participant** (2 → 10 participants = +8 queries).

### `IndividualTransactionValidationTests` (4 tests) — [tests.py:613](../../backend/accounts/tests.py#L613)

Foreign contact → 404 via the API and an error via the serializer directly (`APIRequestFactory` builds a fake request for `context`); own contact validates with **0 queries**; own contact created via the API.

### `ProfileBalanceTests` (4 tests) — [tests.py:677](../../backend/accounts/tests.py#L677)

Per-contact netting and sorting by size; settled and cancelled-out contacts excluded; other users excluded; ≤ 3 queries.

### `DataIntegrityRegressionTests` (6 tests) — [tests.py:762](../../backend/accounts/tests.py#L762)

Added in `646b8bd`. A **regression test** pins a bug that was found and fixed, so it cannot quietly come back. Each test here was written against a real bug that either crashed the server (500) or saved splits that no longer added up to the transaction total.

Helpers:

| Helper | What it does |
|---|---|
| `create(splits, total="100", payer_user=True)` | POSTs `/transactions/` through the real API, so `validate()` and `create()` both run |
| `me(amount)` / `alice_split(amount)` | Build one split dict, so a test reads like the scenario: `[self.me("50"), self.alice_split("50")]` |
| `assert_splits_match_total(transaction_id)` | Re-reads the transaction **from the database** and asserts `Σ split.amount == total_amount` |

| Test | Finding | Proves |
|---|---|---|
| `test_delete_contact_with_individual_transaction_returns_400` | F3 | 400 (not 500), and the contact still exists |
| `test_settle_with_non_numeric_amount_returns_400` | F4 | `"abc"`, `"NaN"`, `"Infinity"` → 400 on **both** settle endpoints (loops over the bad values, `assertEqual(..., bad)` names the failing one) |
| `test_negative_split_and_non_positive_total_rejected` | F20 | you 150 / alice −50 → 400; total 0 → 400 |
| `test_payer_may_have_zero_share` | F20 | you 0 / alice 100 → 201. This guards the fix from being *too* strict |
| `test_settled_participant_amount_cannot_change` | F1 | alice settles 20 of 50; PATCH alice 50 → 30 → 400, and the stored splits still sum to the total |
| `test_old_payer_removed_on_payer_change` | F18 | payer → alice with only alice in the splits → 200, exactly one split, stored sum matches |

Why `assert_splits_match_total` matters: both F1 and F18 returned **200 with a normal-looking response**. A test that only checked the status code would have passed *against the buggy code*. The bug lived in the database rows, so the assertion has to look there.

## 3. Patterns worth copying

| Pattern | Where |
|---|---|
| Builder helpers that make intent obvious (`user_paid(contact, amount, settled)`) | `ContactBalanceTests` |
| "Noise" data that must not leak into results | `seed_mixed()` |
| Small-vs-large comparisons for query counts | every `*_query_count_*` test |
| Comparing a foreign-object response with a non-existent-object response | `test_other_users_contact_returns_404_without_data` |
| Asserting nothing was written after a rejection | `assertFalse(Transaction.objects.exists())` |
| Checking stored rows, not just the response | `assert_splits_match_total()` in `DataIntegrityRegressionTests` |
| One test, several bad inputs, with the input named on failure | `for bad in (...): self.assertEqual(r.status_code, 400, bad)` |
| Testing the *allowed* edge next to the rejected one | `test_payer_may_have_zero_share` beside the negative-split test |
| Calling a serializer directly with a fake request | `serializer_for()` |

## 4. Coverage gaps

| Area | Untested |
|---|---|
| Auth | signup, login, refresh, logout, blacklisting, `protected_view` |
| Contacts | list, create, rename, successful delete, duplicate name (F2). Delete-refused-with-lend/borrow (F3) **is** covered |
| Transactions | delete; total and payer locks in `update()`. Settled-participant lock (F1) and old-payer removal (F18) **are** covered |
| Settlement | successful settle/unsettle on both endpoints; individual delete. Bad settle amounts (F4) **are** covered |
| Authorization | user B reading/patching/deleting user A's transaction |
| JSON rendering | number formats (F17) |
| Frontend | everything |

## 5. Writing a new test — worked example (milestone M8)

> *Illustrative example — not in SpendLog yet.*
> ```python
> class SignupTests(APITestCase):
>
>     def test_mismatched_passwords_rejected(self):
>         response = self.client.post(
>             "/signup/",
>             {"username": "newbie", "password": "abc12345", "password2": "abc99999"},
>             format="json",
>         )
>         self.assertEqual(response.status_code, 400)
>         self.assertEqual(response.data, {"password": ["Password do not match."]})
>         self.assertFalse(User.objects.filter(username="newbie").exists())
>
>     def test_login_returns_token_pair(self):
>         User.objects.create_user("owner", password="pw12345!")
>         response = self.client.post("/login/", {"username": "owner", "password": "pw12345!"}, format="json")
>         self.assertEqual(response.status_code, 200)
>         self.assertEqual(set(response.data), {"access", "refresh"})
> ```

Run it with `USE_SUPABASE=False python manage.py test accounts.tests.SignupTests`.

## Related chapters
- [04_TEST_DATABASE_AND_ISOLATION.md](04_TEST_DATABASE_AND_ISOLATION.md)
- [14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md](../14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md) — each finding is a ready-made test idea
