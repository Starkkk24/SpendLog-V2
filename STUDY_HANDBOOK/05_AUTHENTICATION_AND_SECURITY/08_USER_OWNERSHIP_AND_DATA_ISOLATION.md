# 08 — User Ownership and Data Isolation

> **Module:** 05 Authentication & Security · **Source files:** [views.py](../../backend/accounts/views.py), [serializers.py](../../backend/accounts/serializers.py), [tests.py](../../backend/accounts/tests.py) · This is the authorization and ownership flow diagram for the handbook.

How SpendLog guarantees that user A can never read or change user B's money data.

---

## 1. The ownership graph

Only one table has an explicit owner column: `Contact.owner`. Everything else is owned **through** a contact or the user directly:

```mermaid
flowchart TD
    U["User (request.user)"]
    C["Contact<br/>owner_id = user"]
    T1["Transaction<br/>payer_user = user"]
    T2["Transaction<br/>payer_contact → Contact"]
    S["TransactionSplit<br/>→ Transaction"]
    I["IndividualTransaction<br/>contact → Contact"]
    U -- owns --> C
    U -- paid --> T1
    C -- paid --> T2
    T1 -- has --> S
    T2 -- has --> S
    C -- has --> I
```

| Model | "Belongs to me" means | Query that expresses it |
|---|---|---|
| Contact | `owner = me` | `Contact.objects.filter(owner=user)` |
| Transaction | I paid, or my contact paid | `Q(payer_user=user) \| Q(payer_contact__owner=user)` |
| TransactionSplit | It is in one of my transactions | via the transaction |
| IndividualTransaction | Its contact is mine | `filter(contact__owner=user)` |

> **Why it holds:** because `TransactionSerializer.validate` only accepts *you* or *your contacts* as payer and participants, every transaction is reachable from exactly one user. If that rule were bypassed (e.g. through the admin), ownership would become ambiguous.

## 2. Four isolation techniques used

```mermaid
flowchart LR
    R["request.user"] --> A["① Scoped lookup<br/>get(id=pk, owner=user)<br/>→ 404"]
    R --> B["② Scoped list<br/>filter(owner=user)"]
    R --> C["③ Server-assigned owner<br/>save(owner=request.user)<br/>owner read-only"]
    R --> D["④ Input ownership checks<br/>in serializer.validate<br/>→ 400"]
    R --> E["⑤ Explicit party check<br/>settle/unsettle split<br/>→ 403"]
```

### ① Scoped lookups — "not yours" is "not found"

```python
contact = get_object_or_404(Contact, id=pk, owner=request.user)                 # contact_detail, balance_view, …
transaction_obj = get_object_or_404(get_user_transactions(request.user), id=pk)  # transaction_detail
individual_transaction = IndividualTransaction.objects.select_related("contact").get(
    id=transaction_id, contact__owner=user)                                      # individual views
```

The query itself excludes other users' rows. There is no moment where the foreign object is loaded into memory and then rejected — so there is nothing to leak.

The test that proves it ([tests.py:337-358](../../backend/accounts/tests.py#L337-L358)):

```python
def test_other_users_contact_returns_404_without_data(self):
    stranger = User.objects.create_user("stranger", password="x")
    stranger_contact = Contact.objects.create(owner=stranger, name="secret")
    IndividualTransaction.objects.create(contact=stranger_contact, direction="lend", amount=500, ...)

    unknown = self.client.get("/contacts/999999/balance/")

    for settled in ("false", "true"):
        response = self.client.get(f"/contacts/{stranger_contact.id}/balance/?settled={settled}")
        self.assertEqual(response.status_code, 404)
        # Same response as a missing id, so contact existence isn't leaked.
        self.assertEqual(response.data, unknown.data)
        self.assertNotIn("secret", str(response.content))
        self.assertNotIn("500", str(response.content))
```

### ② Scoped lists

```python
Contact.objects.filter(owner=request.user)                     # contact_list
get_user_transactions(request.user)                            # transaction_list
IndividualTransaction.objects.filter(contact__owner=user)      # profile_balance_view
```

`ProfileBalanceTests.test_other_users_contacts_are_excluded` and `ContactBalanceTests.test_other_users_data_is_excluded` assert that strangers' data never affects your numbers.

### ③ Server-assigned ownership

```python
class ContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contact
        fields = "__all__"
        read_only_fields = ["owner"]        # client cannot set it
...
serializer.save(owner=request.user)     # the server sets it
```

The same pattern for individual transactions: `contact` is read-only in the serializer; the view passes the URL's (already ownership-checked) contact into `save(contact=contact)`.

### ④ Input ownership checks

A transaction *references* other objects by id in its body. Those ids could point at anyone's contacts, so `validate()` checks each:

| Input | Check | Error |
|---|---|---|
| `payer_user` | must equal `request.user` | `{"payer_user": "You can only select yourself."}` |
| `payer_contact` | `owner_id == user.id` | `{"payer_contact": "You can only use your own contacts."}` |
| `splits[].user` | must equal `request.user` | `{"splits": "You can only use yourself as a user participant."}` |
| `splits[].contact` | `owner_id == user.id` | `{"splits": "You can only use your own contacts."}` |

Tests: `test_foreign_contact_rejected_as_payer`, `test_foreign_contact_rejected_as_participant` (both also assert `Transaction.objects.exists()` is false — nothing was written).

### ⑤ Explicit party check (splits)

Splits are settled by split id, and a split may belong to a transaction paid by your contact — so a simple `owner=` filter does not fit. The view loads the split, then checks the two legal relationships, returning **403** otherwise ([04_BACKEND/04_FUNCTION_BASED_VIEWS.md §7](../04_BACKEND/04_FUNCTION_BASED_VIEWS.md)).

## 3. Attack scenarios and outcomes

| Attacker (valid user B) tries | Result |
|---|---|
| `GET /contacts/<A's contact id>/` | 404 |
| `GET /contacts/<A's contact id>/balance/` | 404, same body as a non-existent id |
| `GET /transactions/<A's transaction id>/` | 404 |
| `POST /transactions/` with `payer_contact = A's contact` | 400, nothing written |
| `POST /transactions/` with a split for `user = A` | 400 (`You can only use yourself…`) |
| `POST /transaction-splits/<A's split id>/settle/` | **403** (reveals that the split id exists) |
| `DELETE /individual-transactions/<A's id>/` | 404 |
| `POST /contacts/` with `{"name": "x", "owner": A}` | 201, but owner is **B** (field ignored) |
| `PATCH /contacts/<B's own id>/` with `{"owner": A}` | 200, owner unchanged |
| Read A's data via `/profile/balance/` | Impossible — computed only from B's rows |

## 4. Where isolation is *not* enforced by the app

| Place | Note |
|---|---|
| Django admin | A superuser sees and edits everything — by design |
| The database | No row-level security; anyone with the database credentials sees everything. Supabase offers Postgres Row Level Security, but SpendLog connects as a single database user and enforces isolation in Django |
| Uniqueness of contact names | Per owner, enforced by the database |

## Practical exercise
Write a test: user B tries to `PATCH /transactions/<A's id>/` with a new note. Assert 404 and that A's note is unchanged. (No such test exists yet.)

## Related chapters
- [01_AUTHENTICATION_VS_AUTHORIZATION.md](01_AUTHENTICATION_VS_AUTHORIZATION.md)
- [12_TESTING_AND_DEBUGGING/02_BACKEND_TEST_SUITE_WALKTHROUGH.md](../12_TESTING_AND_DEBUGGING/02_BACKEND_TEST_SUITE_WALKTHROUGH.md)
