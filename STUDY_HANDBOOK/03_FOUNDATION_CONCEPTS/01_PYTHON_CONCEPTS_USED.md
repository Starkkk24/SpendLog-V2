# 01 — Python Concepts Used in SpendLog

> **Module:** 03 Foundation Concepts · **Read time:** 45 minutes · **Source files:** `backend/accounts/*.py`, `backend/backend/settings.py`

Every Python feature the backend relies on, explained from zero and shown in SpendLog's own code. Read this before [04_BACKEND](../04_BACKEND/01_DJANGO_PROJECT_STRUCTURE.md).

---

## 1. Modules and imports

**Concept.** A *module* is a `.py` file. A *package* is a folder of modules (traditionally with an `__init__.py`). `import` makes names from another module available in this one.

**SpendLog.** The top of [views.py](../../backend/accounts/views.py):

```python
from django.db import transaction as db_transaction     # import a name and rename it
from django.db.models import F, Q                         # import two names
from decimal import Decimal                               # standard library
from rest_framework.decorators import api_view, permission_classes
from .models import Contact, Transaction, TransactionSplit, IndividualTransaction   # "." = this package
from .serializers import ContactSerializer, SignupSerializer, TransactionSerializer, IndividualTransactionSerializer
```

| Form | Meaning |
|---|---|
| `from X import Y` | Bring `Y` from module `X` into this file |
| `from X import Y as Z` | …and call it `Z` here. `views.py` renames Django's `transaction` to `db_transaction` because it uses `transaction` as a variable name for `Transaction` model objects. |
| `from .models import …` | Relative import: the `models.py` next to this file (inside `accounts/`) |
| `import os` | Import the whole module; use it as `os.environ` |

**Runtime.** The first time a module is imported, Python runs it top to bottom and caches it. That is why a typo in `settings.py` crashes Django at startup — settings are imported before anything else.

> **Watch out:** `views.py` imports `Response` three times (lines 9, 13, 73), `APIView` and `RefreshToken` twice each (lines 12/72, 15/74), and `render` without using it (finding F14). Harmless — Python just rebinds the same name — but tidy-up material.

## 2. Classes and objects

**Concept.** A *class* is a blueprint. An *object* (instance) is one thing built from it. Classes bundle *attributes* (data) and *methods* (functions that act on that data).

**SpendLog.** A model is a class; each database row becomes an object:

```python
# backend/accounts/models.py
class Contact(models.Model):
    owner = models.ForeignKey(User, on_delete=models.PROTECT, related_name="contacts")
    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name
```

- `class Contact(...)` — defines the blueprint.
- `owner`, `name`, `created_at` — *class attributes*; Django reads them to build the table.
- `def __str__(self)` — a *method*; `__str__` is special: Python calls it when the object is converted to text (the admin uses it to label rows).

Creating and using objects:

```python
contact = Contact.objects.create(owner=user, name="alice")   # an object (and a row)
contact.name          # "alice"  — attribute access
str(contact)          # "alice"  — calls __str__
```

## 3. Inheritance

**Concept.** `class Child(Parent):` makes `Child` start with everything `Parent` has; it can add or override things. Inheritance lets frameworks give you behaviour for free.

**SpendLog.**

| Class | Inherits from | What it gets for free |
|---|---|---|
| `Contact(models.Model)` | Django's `Model` | `.save()`, `.delete()`, `.objects`, table mapping |
| `LoginAPI(APIView)` | DRF's `APIView` | request parsing, method dispatch, authentication, JSON responses |
| `TransactionSerializer(serializers.ModelSerializer)` | DRF's `ModelSerializer` | auto-generated fields, `is_valid()`, `.data`, default `create()`/`update()` (which SpendLog overrides) |
| `TransactionQueryCountTests(APITestCase)` | DRF's `APITestCase` | a test client, a fresh test database per test, assertions |
| `ContactAdmin(admin.ModelAdmin)` | Django's `ModelAdmin` | a whole admin screen from a few attributes |

**Overriding.** `TransactionSerializer` defines its own `create()` and `update()`. When DRF calls `serializer.save()`, Python looks up `create` on *your* class first, finds your version, and uses it instead of DRF's default. That is how SpendLog adds atomic split creation.

## 4. `self`

**Concept.** Inside a method, `self` is the object the method was called on. Python passes it automatically: `serializer.validate(data)` becomes `TransactionSerializer.validate(serializer, data)`.

**SpendLog.**

```python
# backend/accounts/serializers.py — TransactionSerializer.validate
def validate(self, data):
    user = self.context["request"].user        # the context dict given when this serializer was created
    ...
    if self.instance and not payer_fields_submitted:
        payer_user = self.instance.payer_user  # the existing Transaction when updating, None when creating
```

- `self.context` — the dictionary passed in as `TransactionSerializer(..., context={"request": request})`.
- `self.instance` — the model object passed as the first argument when *updating* (`TransactionSerializer(transaction_obj, data=...)`); `None` when *creating*. This one attribute is how `validate()` knows whether it is handling a POST or a PATCH.

In views, `def post(self, request)` — `self` is the `LoginAPI` instance DRF created for this request; SpendLog's views never use it, but it must be there.

## 5. Functions, parameters and return values

**Concept.** `def name(parameters):` defines a function; `return value` sends a result back. Parameters can be positional (`f(a, b)`), keyword (`f(a=1)`), or have defaults (`def f(x, exitMs=220)`).

**SpendLog.**

```python
def ledger_balance(rows):                       # one positional parameter
    return sum(                                  # returns a number
        (row["remaining_amount"] if row["amount"] > 0 else -row["remaining_amount"])
        for row in rows
        if row["remaining_amount"] > 0
    )
```

Keyword arguments are everywhere in Django:

```python
get_object_or_404(Contact, id=pk, owner=request.user)   # 1 positional + 2 keyword
split.save(update_fields=["settled_amount"])            # keyword with a list value
```

Default values:

```python
settled_param = request.query_params.get("settled", "false")   # "false" if missing
```

## 6. Unpacking with `*` and `**`

**Concept.** `**dict` spreads a dictionary into keyword arguments; `*list` spreads a list into positional ones.

**SpendLog.**

```python
# serializers.py — TransactionSerializer.create
transaction_obj = Transaction.objects.create(**validated_data)
# if validated_data == {"payer_user": u, "total_amount": Decimal("450"), "note": "Dinner", ...}
# this is exactly Transaction.objects.create(payer_user=u, total_amount=Decimal("450"), note="Dinner", ...)

TransactionSplit(transaction=transaction_obj, settled_amount=..., **split_data)
# split_data == {"user": u, "contact": None, "amount": Decimal("150")}
```

## 7. Decorators

**Concept.** A decorator is a function that takes a function and returns a new (wrapped) function. `@decorator` above a `def` is shorthand for `f = decorator(f)`.

> *Illustrative example — not SpendLog code.*
> ```python
> def shout(func):
>     def wrapper(*args, **kwargs):
>         return func(*args, **kwargs).upper()
>     return wrapper
>
> @shout
> def greet(name):
>     return f"hello {name}"
>
> greet("stark")   # "HELLO STARK"
> ```

**SpendLog.**

```python
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def contact_list(request):
    ...
```

Decorators apply **bottom-up**: `permission_classes` wraps the function first (it attaches the permission list to it), then `api_view` turns the result into a DRF view that reads that list, rejects other methods with 405, authenticates, and checks permissions before calling your code. Both decorators take arguments, so they are *decorator factories*: `api_view(["GET","POST"])` returns the actual decorator. Full explanation: [04_BACKEND/04_FUNCTION_BASED_VIEWS.md](../04_BACKEND/04_FUNCTION_BASED_VIEWS.md).

Other decorators in SpendLog: `@admin.register(Contact)` in [admin.py](../../backend/accounts/admin.py).

## 8. Exceptions

**Concept.** An exception is an error object that stops normal flow. `raise` throws one; `try/except` catches it.

**SpendLog — catching a "not found":**

```python
# views.py — settle_split_view
try:
    split = TransactionSplit.objects.select_related(...).get(id=split_id)
except TransactionSplit.DoesNotExist:
    return Response({"error": "Split not found."}, status=404)
```

`.get()` raises `Model.DoesNotExist` when no row matches. Each model has its own `DoesNotExist` class.

**SpendLog — raising a validation error:**

```python
# serializers.py
if split_total != total_amount:
    raise serializers.ValidationError({
        "splits": "The total of all split amounts must equal the transaction total."
    })
```

DRF's `is_valid()` catches `ValidationError` and turns it into `serializer.errors`, which the view returns with status 400.

**SpendLog — catching too much:**

```python
# views.py — LogoutAPI
try:
    token = RefreshToken(refresh_token)
    token.blacklist()
    return Response({"message": "Logged out"})
except:
    return Response({"error": "Invalid token"}, status=400)
```

A bare `except:` catches *everything*, including programming mistakes, and hides them as "Invalid token". `except TokenError:` would be precise.

**SpendLog — catching too little (finding F4, fixed in `646b8bd`):** the settle views used to contain:

```python
try:
    amount = Decimal(str(amount))
except (ValueError, TypeError):
    return Response({"error": "Invalid settlement amount."}, status=400)
```

`Decimal("abc")` raises `decimal.InvalidOperation`, which is **not** a `ValueError`, so it escaped and Django returned 500 (Verified (run) during the audit). The fix names the right exception and moves the parsing into one helper:

```python
# views.py — parse_amount
try:
    amount = Decimal(str(value))
except (InvalidOperation, ValueError, TypeError):
    return None
return amount if amount.is_finite() else None
```

The lesson: before writing an `except`, check which exception the call *actually* raises (try it in a Python shell: `Decimal("abc")`). Catch exactly that, neither everything (bare `except:`) nor too little.

## 9. Context managers (`with`)

**Concept.** `with X:` runs setup code before the block and guaranteed cleanup code after it, even if an exception happens inside.

**SpendLog.**

```python
# serializers.py — TransactionSerializer.create
with transaction.atomic():
    transaction_obj = Transaction.objects.create(**validated_data)
    TransactionSplit.objects.bulk_create([...])
```

`transaction.atomic()` opens a database transaction on entry. Leaving the block normally **commits**; leaving it with an exception **rolls back**, undoing the `Transaction` insert too. In tests, `with CaptureQueriesContext(connection) as ctx:` records every SQL query run inside the block.

## 10. Comprehensions and generator expressions

**Concept.** Compact syntax for building collections from loops.

| Kind | Syntax | SpendLog example |
|---|---|---|
| List comprehension | `[expr for x in items if cond]` | `[row for row in rows if row["settled_amount"] > 0]` (balance_view) |
| Dict comprehension | `{k: v for x in items}` | `existing_splits = {(("user", s.user_id) if s.user_id else ("contact", s.contact_id)): s for s in instance.splits.all()}` (update) |
| Generator expression | `sum(expr for x in items)` | `sum(split.amount - split.settled_amount for split in obj.splits.all())` |
| `any(...)` | True if any element is true | `any(split.settled_amount > 0 and key != original_payer_key for key, split in existing_splits.items())` |

## 11. Truthiness and the "exactly one" trick

**Concept.** In a condition, `None`, `0`, `""`, `[]`, `{}` count as false; most other values as true. `bool(x)` converts explicitly.

**SpendLog.**

```python
# Exactly one payer
if bool(payer_user) == bool(payer_contact):
    raise serializers.ValidationError("Exactly one of payer_user or payer_contact must be provided.")
```

| payer_user | payer_contact | bool == bool? | Result |
|---|---|---|---|
| User | None | True == False → no | OK |
| None | Contact | False == True → no | OK |
| None | None | False == False → yes | error |
| User | Contact | True == True → yes | error |

It is an exclusive-or written with equality.

## 12. Other features you will meet

| Feature | Example in SpendLog | Meaning |
|---|---|---|
| f-strings | `f"contact:{split_contact.id}"` | Insert values into text |
| Conditional expression | `payer_key = (f"user:{payer_user.id}" if payer_user else f"contact:{payer_contact.id}")` in `validate` | Inline if/else |
| `lambda` | `rows.sort(key=lambda row: row["date"], reverse=True)` | Small anonymous function |
| Nested function | `def add(contact, amount):` inside `profile_balance_view` | A helper that can see the outer function's variables (`contacts`) |
| `dict.setdefault` | `contacts.setdefault(contact.id, {...})` | Get the value for a key, inserting a default first if missing |
| `isinstance` | `if isinstance(split, TransactionSplit):` in `validate` | Check an object's type (splits may be model objects or dicts) |
| Sets | `participants = set()` … `if participant_key in participants:` | Fast membership checks for duplicates |
| Tuples as keys | `("user", 3)` | Immutable pairs used as dictionary keys in `update()` |
| `Decimal` | `Decimal(str(amount))` | Exact base-10 arithmetic for money |
| `timedelta` | `timedelta(minutes=10)` in `SIMPLE_JWT` | A duration |
| `pathlib.Path` | `BASE_DIR = Path(__file__).resolve().parent.parent` | File paths; `BASE_DIR / "db.sqlite3"` joins paths |
| `os.environ` | `os.environ.get("DEBUG", "True")` | Read environment variables |
| Type hints | Not used in the backend | (The frontend uses TypeScript instead) |

## Check yourself
1. Why does `views.py` import Django's `transaction` as `db_transaction`?
2. What is `self.instance` in `TransactionSerializer.validate` during a POST? During a PATCH?
3. Rewrite `@permission_classes([IsAuthenticated])` without the `@` syntax.
4. What does `Transaction.objects.create(**validated_data)` expand to?
5. Why does a bad settle amount like `"abc"` produce a 500 instead of a 400?

Tick these in [LEARNING_PROGRESS.md §2.2](../00_START_HERE/LEARNING_PROGRESS.md).

## Related chapters
- [02_DJANGO_FUNDAMENTALS.md](02_DJANGO_FUNDAMENTALS.md)
- [14_APPENDICES/04_IMPORTS_AND_DECORATORS_REFERENCE.md](../14_APPENDICES/04_IMPORTS_AND_DECORATORS_REFERENCE.md)
