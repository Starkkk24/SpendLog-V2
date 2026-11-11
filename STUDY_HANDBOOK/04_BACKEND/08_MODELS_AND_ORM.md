# 08 — Models and the ORM

> **Module:** 04 Backend · **Source file:** [backend/accounts/models.py](../../backend/accounts/models.py) (142 lines) · **Prerequisites:** [03_FOUNDATION_CONCEPTS/07_DATABASE_FUNDAMENTALS.md](../03_FOUNDATION_CONCEPTS/07_DATABASE_FUNDAMENTALS.md)

Schema-level detail (keys, constraints, ER diagram) lives in [07_DATABASE](../07_DATABASE/01_DATABASE_FILE_AND_SCHEMA_MAP.md). This chapter focuses on the Python side: how the model classes are written and how SpendLog queries them.

---

## 1. Concept: a model is a table described in Python

```python
class Contact(models.Model):              # → table accounts_contact
    owner = models.ForeignKey(...)        # → column owner_id (integer, FK to auth_user.id)
    name = models.CharField(max_length=100)   # → varchar(100)
    created_at = models.DateTimeField(auto_now_add=True)  # → timestamp with time zone
```

Django adds an `id` primary key automatically (`BigAutoField`), derives the table name `<app>_<model>` and builds a *manager*, `Contact.objects`, for queries.

## 2. The four SpendLog models

### `Contact`

```python
class Contact(models.Model):
    owner = models.ForeignKey(User, on_delete=models.PROTECT, related_name="contacts")
    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["owner", "name"], name="unique_contact_per_owner")]

    def __str__(self):
        return self.name
```

| Element | Meaning |
|---|---|
| `ForeignKey(User, …)` | Many contacts → one user |
| `on_delete=models.PROTECT` | Deleting a user who still has contacts raises `ProtectedError` |
| `related_name="contacts"` | Lets you go backwards: `user.contacts.all()`. (The code still carries the learning note `#what is related_name ?` — this is the answer.) Without it Django would name it `user.contact_set`. |
| `auto_now_add=True` | Set once, at insert time |
| `UniqueConstraint(owner, name)` | Database-level rule: no duplicate names per user |
| `__str__` | Text shown in the admin and shell |

### `Transaction`

```python
class Transaction(models.Model):
    payer_user = models.ForeignKey(User, on_delete=models.PROTECT, null=True, blank=True,
                                   related_name="transactions_paid_as_user")
    payer_contact = models.ForeignKey(Contact, on_delete=models.PROTECT, null=True, blank=True,
                                      related_name="transactions_paid_as_contact")
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    note = models.TextField(blank=True)
    transaction_datetime = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        payer = self.payer_user or self.payer_contact
        return f"{payer} - ₹{self.total_amount}"
```

| Element | Meaning |
|---|---|
| `null=True` | The **database** column may be `NULL` |
| `blank=True` | **Validation** (forms/serializers) may leave it empty. Together they make the field optional. |
| Two payer fields | Exactly one is set (enforced by `TransactionSerializer.validate`) |
| `DecimalField(max_digits=10, decimal_places=2)` | Up to 99,999,999.99; exact decimal storage |
| `TextField(blank=True)` | Unlimited text; empty string allowed (not `NULL`) |
| `transaction_datetime` | When the expense happened (user-chosen), vs `created_at` (when it was recorded) |

### `TransactionSplit`

```python
class TransactionSplit(models.Model):
    transaction = models.ForeignKey(Transaction, on_delete=models.CASCADE, related_name="splits")
    user = models.ForeignKey(User, on_delete=models.PROTECT, null=True, blank=True,
                             related_name="transaction_splits_as_user")
    contact = models.ForeignKey(Contact, on_delete=models.PROTECT, null=True, blank=True,
                                related_name="transaction_splits_as_contact")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    settled_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["transaction", "user"], name="unique_user_per_transaction"),
            models.UniqueConstraint(fields=["transaction", "contact"], name="unique_contact_per_transaction"),
        ]
```

| Element | Meaning |
|---|---|
| `on_delete=models.CASCADE` on `transaction` | Deleting a transaction deletes its splits (migration `0004`) |
| `related_name="splits"` | `transaction.splits.all()` — used by the serializer and `prefetch_related("splits__…")` |
| `user` **or** `contact` | The participant |
| `settled_amount default=0` | Repayments recorded so far |
| Two unique constraints | A participant appears at most once per transaction. In SQL, `NULL`s are not equal to each other, so many splits with `user = NULL` (contact splits) do not violate `(transaction, user)` |

### `IndividualTransaction`

```python
class IndividualTransaction(models.Model):
    DIRECTION_CHOICES = [("lend", "Lend"), ("borrow", "Borrow")]

    contact = models.ForeignKey(Contact, on_delete=models.PROTECT, related_name="individual_transactions")
    direction = models.CharField(max_length=10, choices=DIRECTION_CHOICES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    settled_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    note = models.TextField(blank=True)
    transaction_datetime = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
```

| Element | Meaning |
|---|---|
| `choices` | Each pair is `(stored value, human label)`. Only `"lend"`/`"borrow"` pass validation; the database column itself is a plain `varchar(10)` |
| No owner field | Ownership is *through* the contact: `IndividualTransaction.objects.filter(contact__owner=user)` |
| No `__str__` | The admin shows "IndividualTransaction object (1)" |

## 3. The QuerySet API as SpendLog uses it

| Method | Returns | SpendLog example | SQL idea |
|---|---|---|---|
| `.filter(**conditions)` | QuerySet | `Contact.objects.filter(owner=request.user)` | `WHERE owner_id = 1` |
| `.get(**conditions)` | one object; raises `DoesNotExist` / `MultipleObjectsReturned` | `Contact.objects.get(id=contact_id, owner=user)` | `WHERE … LIMIT 21` |
| `get_object_or_404(model_or_qs, **conditions)` | one object; raises `Http404` | `get_object_or_404(get_user_transactions(user), id=pk)` | same |
| `.create(**fields)` | saved object | `Contact.objects.create(owner=..., name=...)` (tests); `Transaction.objects.create(**validated_data)` | `INSERT` |
| `.bulk_create([objs])` | list of objects | splits in `TransactionSerializer.create` | one multi-row `INSERT` |
| `obj.save()` | — | `instance.save()` in `update()` | `UPDATE` all columns |
| `obj.save(update_fields=[...])` | — | `split.save(update_fields=["settled_amount"])` | `UPDATE … SET settled_amount = …` |
| `obj.delete()` / `qs.delete()` | counts | `contact.delete()`, `transaction_obj.delete()` | `DELETE` (+ cascades) |
| `.exists()` | bool | `TransactionSplit.objects.filter(contact=contact).exists()` | `SELECT 1 … LIMIT 1` |
| `.update(**fields)` | number of rows | `….update(settled_amount=F("amount"))` in settle-all | single `UPDATE … WHERE …` |
| `.order_by(...)` | QuerySet | `.order_by("-transaction_datetime", "-created_at")` | `ORDER BY … DESC` |
| `.select_related(...)` | QuerySet | `"payer_user", "payer_contact"` | `JOIN` |
| `.prefetch_related(...)` | QuerySet | `"splits__user", "splits__contact"` | extra `SELECT … WHERE id IN (…)` |
| `.all()` on a relation | QuerySet | `obj.splits.all()` | (uses the prefetch cache if present) |

### Field lookups (the `__` syntax)

| Lookup | Example | Meaning |
|---|---|---|
| exact (default) | `owner=user` | `owner_id = user.id` |
| follow a relation | `payer_contact__owner=user` | JOIN contact, compare its `owner_id` |
| two hops | `transaction__payer_contact__owner=user` | split → transaction → contact → owner |
| `__isnull` | `contact__isnull=False` | `contact_id IS NOT NULL` |
| `__lt` | `settled_amount__lt=F("amount")` | less than another column |

### `Q` and `F` objects

```python
from django.db.models import F, Q

# Q: build OR conditions (filter's keyword arguments are always AND)
Transaction.objects.filter(Q(payer_user=user) | Q(payer_contact__owner=user))

# Q with two conditions each (AND inside, OR between)
TransactionSplit.objects.filter(
    Q(transaction__payer_user=user, contact=contact) |
    Q(transaction__payer_contact=contact, user=user)
)

# F: refer to another column in the same row, computed by the database
TransactionSplit.objects.filter(settled_amount__lt=F("amount")).update(settled_amount=F("amount"))
```

`F("amount")` means "the value of this row's `amount` column". The `update()` above runs as one SQL statement — no Python loop, no race between reading and writing.

### Laziness and evaluation

QuerySets do not touch the database until evaluated:

```python
qs = get_user_transactions(user)      # no SQL yet
obj = qs.get(id=pk)                   # SQL now: SELECT … WHERE (…) AND id = pk LIMIT 21, then prefetches
```

Evaluation triggers: iteration (`for split in relevant_splits`), `list()`, `len()`, `bool()`, slicing with a step, `.get()`, `.exists()`, `.count()`, and serializing.

## 4. Reverse relations — the `related_name`s

| Forward (on the child) | Reverse name (on the parent) | Example |
|---|---|---|
| `Contact.owner` → User | `contacts` | `user.contacts.count()` |
| `Transaction.payer_user` → User | `transactions_paid_as_user` | `user.transactions_paid_as_user.all()` |
| `Transaction.payer_contact` → Contact | `transactions_paid_as_contact` | |
| `TransactionSplit.transaction` → Transaction | `splits` | `transaction.splits.all()` |
| `TransactionSplit.user` → User | `transaction_splits_as_user` | |
| `TransactionSplit.contact` → Contact | `transaction_splits_as_contact` | |
| `IndividualTransaction.contact` → Contact | `individual_transactions` | `contact.individual_transactions.exists()` |

SpendLog's code mostly queries from the child side (`TransactionSplit.objects.filter(contact=contact)`); the reverse names are mainly used by `prefetch_related("splits__…")` and the serializer's `obj.splits.all()`.

## 5. `_id` attributes — free foreign-key values

Every `ForeignKey` named `x` also gives an attribute `x_id` holding the raw column value:

```python
contact.owner        # loads the User (a query, unless cached or select_related)
contact.owner_id     # the integer already in the row — no query
```

`optimization v1` replaced `payer_contact.owner != user` with `payer_contact.owner_id != user.id` in the serializers for exactly this reason. `contact_ledger` uses `transaction.payer_user_id == user.id` the same way.

## 6. Model methods

Only `__str__` is defined (on `Contact`, `Transaction`, `TransactionSplit`). There are no custom managers, no `save()` overrides, no properties such as `remaining_amount` on the model — that arithmetic is repeated in serializers and views. A small refactor would add:

> *Illustrative example — not SpendLog code.*
> ```python
> class TransactionSplit(models.Model):
>     ...
>     @property
>     def remaining_amount(self):
>         return self.amount - self.settled_amount
> ```

## Check yourself
1. What is the difference between `null=True` and `blank=True`?
2. Write the reverse lookup to get every split for a transaction.
3. Why can many contact splits exist in the same transaction despite `UniqueConstraint(transaction, user)`?
4. What does `F("amount")` do in `settle_contact_view`, and why is that better than a Python loop?
5. When is `contact.owner_id` better than `contact.owner`?

## Related chapters
- [07_DATABASE/03_TABLES_FIELDS_AND_RELATIONSHIPS.md](../07_DATABASE/03_TABLES_FIELDS_AND_RELATIONSHIPS.md)
- [07_DATABASE/05_DJANGO_ORM_AND_SQL.md](../07_DATABASE/05_DJANGO_ORM_AND_SQL.md)
- [10_OPTIMIZATION_AND_PERFORMANCE/03_SELECT_RELATED_AND_PREFETCH_RELATED.md](../10_OPTIMIZATION_AND_PERFORMANCE/03_SELECT_RELATED_AND_PREFETCH_RELATED.md)
