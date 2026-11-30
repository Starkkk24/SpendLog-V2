# 06 — Serializers

> **Module:** 04 Backend · **Source file:** [backend/accounts/serializers.py](../../backend/accounts/serializers.py) (570 lines) · **Read time:** 50 minutes

Serializers are the heart of SpendLog's backend rules. This chapter builds the idea from zero, then walks through all five serializers. The large `validate()` / `create()` / `update()` methods of `TransactionSerializer` get their own chapter: [07_VALIDATION_AND_SAVE_LIFECYCLE.md](07_VALIDATION_AND_SAVE_LIFECYCLE.md).

---

## 1. What serialization is, and why an API needs it

Django models are Python objects. HTTP carries text. Something must translate in both directions, and check incoming data on the way in.

```mermaid
flowchart LR
    subgraph Out["Serialization (response)"]
        direction LR
        M1["Contact object<br/>(Python)"] -->|"ContactSerializer(obj).data"| D1["dict<br/>{'id': 4, 'name': 'alice', …}"] -->|"Response → JSON renderer"| J1["JSON text"]
    end
    subgraph In["Deserialization (request)"]
        direction LR
        J2["JSON text"] -->|"request.data"| D2["dict"] -->|"Serializer(data=…).is_valid()"| V2["validated_data<br/>(Python types)"] -->|".save() → create()/update()"| M2["Model object + DB row"]
    end
```

| Direction | Input | Output | Called as |
|---|---|---|---|
| Serialize | model instance(s) | `serializer.data` (dict or list of dicts) | `ContactSerializer(contact)` / `(contacts, many=True)` |
| Deserialize + validate | `request.data` | `serializer.validated_data` or `serializer.errors` | `ContactSerializer(data=request.data)` then `.is_valid()` |
| Save | `validated_data` | a model instance | `.save()` → your `create()` (no instance) or `update()` (instance given) |

## 2. The serializer lifecycle

```mermaid
flowchart TD
    A["serializer = XSerializer(instance?, data=request.data, partial?, context?)"] --> B["serializer.is_valid()"]
    B --> C["1 · Field validation<br/>each field's to_internal_value()<br/>types, required, max_length, choices, PK lookups"]
    C --> D["2 · validate_&lt;field&gt;() methods<br/>(none in SpendLog)"]
    D --> E["3 · validate(self, data)<br/>cross-field rules"]
    E --> F{"any ValidationError?"}
    F -- yes --> G["serializer.errors = {field: [messages]}<br/>is_valid() returns False"]
    F -- no --> H["serializer.validated_data = data<br/>is_valid() returns True"]
    H --> I["serializer.save(**extra)"]
    I --> J{"instance given?"}
    J -- no --> K["create(validated_data + extra)"]
    J -- yes --> L["update(instance, validated_data + extra)"]
    K --> M["serializer.instance = returned object"]
    L --> M
    M --> N["serializer.data → to_representation(instance)"]
```

| Stage | SpendLog example |
|---|---|
| Field validation | `"total_amount": "abc"` → `{"total_amount": ["A valid number is required."]}` |
| Missing required fields | `POST /transactions/ {}` → `{"total_amount": ["This field is required."], "transaction_datetime": [...], "splits": [...]}` (Verified (run)) |
| `validate()` | Splits must sum to the total |
| `save(owner=request.user)` | Extra keyword arguments are merged into `validated_data` before `create()` |
| `.data` after save | The saved object rendered back to a dict |

## 3. `Serializer` vs `ModelSerializer`

A plain `Serializer` declares every field by hand and needs hand-written `create()`/`update()`. A `ModelSerializer` reads a model and:

1. generates a field for each model field listed in `Meta.fields` (with the right type, `max_length`, `required`, `allow_null`…),
2. generates validators for unique fields,
3. provides default `create()` (`Model.objects.create(**validated_data)`) and `update()` (set attributes, `save()`).

All five SpendLog serializers are `ModelSerializer`s.

### The `Meta` inner class

```python
class Meta:
    model = Contact                  # which model
    fields = "__all__"               # which fields ("__all__" or a list)
    read_only_fields = ["owner"]     # output-only: ignored in input
```

`Meta` is just a nested class DRF reads for configuration — a common Django pattern (models have one too).

### Field options you will see

| Option | Meaning | SpendLog |
|---|---|---|
| `read_only=True` / `read_only_fields` | Appears in output; ignored if sent in input | `owner`, `settled_amount`, `remaining_amount` |
| `write_only=True` | Accepted in input; never output | `password`, `password2` |
| `source="contact.name"` | Read the value from a different attribute path | `contact_name` in `IndividualTransactionSerializer` |
| `SerializerMethodField()` | Output-only value from a `get_<name>(self, obj)` method | names, `remaining_amount`, `settled` |
| `many=True` | A list of nested items | `splits = TransactionSplitSerializer(many=True)` |
| `partial=True` (on the serializer) | All fields optional (PATCH) | contact and transaction PATCH |

## 4. `SignupSerializer`

```python
# serializers.py:7-31
class SignupSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    password2 = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["username", "password", "password2"]

    def validate(self, data):
        if data["password"] != data["password2"]:
            raise serializers.ValidationError({"password" : "Password do not match."})
        return data

    def create(self, validated_data):
        validated_data.pop("password2")
        user = User.objects.create_user(
            username=validated_data["username"].strip(),
            password=validated_data["password"]
        )
        return user
```

| Line | Explanation |
|---|---|
| `password = CharField(write_only=True)` | Overrides the auto-generated `password` field so the hash is never returned |
| `password2` | Not a model field — exists only for confirmation. Must be listed in `fields` and declared explicitly |
| `username` (auto-generated) | Gets Django's `UnicodeUsernameValidator`, `max_length=150` and a `UniqueValidator` — the source of `"A user with that username already exists."` |
| `validate()` | Cross-field check. Passing a **dict** to `ValidationError` attaches the message to a field: response `{"password": ["Password do not match."]}`, which the signup page shows under the confirm field |
| `create()` override | The default would call `User.objects.create(...)` and store the password **in plain text** and choke on `password2`. Overriding to `create_user()` hashes it |
| `.strip()` | Defensive; DRF's `CharField` already trims leading/trailing whitespace by default (`trim_whitespace=True`) |

> **Watch out (F5), Verified (run):**
> - `trim_whitespace=True` also applies to `password` and `password2`. A password `" pass word "` is stored as `"pass word"`. `LoginAPI` does **not** trim, so logging in with the exact original password fails. Fix: `CharField(write_only=True, trim_whitespace=False)`.
> - Django's `AUTH_PASSWORD_VALIDATORS` are not run (`"1"` is accepted). Fix: call `django.contrib.auth.password_validation.validate_password(data["password"])` in `validate()`.

Real responses captured during the audit:

```json
{"username": ["A user with that username already exists."]}
{"password": ["Password do not match."]}
{"username": ["Enter a valid username. This value may contain only letters, numbers, and @/./+/-/_ characters."]}
```

## 5. `ContactSerializer`

```python
# serializers.py:33-37
class ContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contact
        fields = "__all__"
        read_only_fields = ["owner"]
```

The smallest serializer, with the most important security line: **`owner` is read-only**. A client sending `{"name": "x", "owner": 99}` cannot assign the contact to user 99; the view sets the owner itself:

```python
serializer.save(owner=request.user)     # views.py:98
```

Output example (Verified (run)): `{"id": 1, "name": "alice", "created_at": "2026-11-07T05:27:52.439274Z", "owner": 1}`.

> **Watch out (F2):** because `owner` is read-only, DRF does not generate the validator for the `(owner, name)` unique constraint. A duplicate name therefore reaches the database, which raises `IntegrityError` → **500** (Verified (run)). Fix: a `validate_name()` method that checks `Contact.objects.filter(owner=self.context["request"].user, name=value).exists()`, passing `context` from the view.

## 6. `TransactionSplitSerializer`

```python
# serializers.py:40-78
class TransactionSplitSerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()
    contact_name = serializers.SerializerMethodField()
    remaining_amount = serializers.SerializerMethodField()
    settled = serializers.SerializerMethodField()

    class Meta:
        model = TransactionSplit
        fields = ["id", "user", "user_name", "contact", "contact_name",
                  "amount", "settled_amount", "remaining_amount", "settled"]
        read_only_fields = ["id", "settled_amount", "remaining_amount", "settled"]

    def get_user_name(self, obj):
        return obj.user.username if obj.user else None

    def get_contact_name(self, obj):
        return obj.contact.name if obj.contact else None

    def get_remaining_amount(self, obj):
        return obj.amount - obj.settled_amount

    def get_settled(self, obj):
        return obj.settled_amount == obj.amount
```

| Field | Input? | Output | How |
|---|---|---|---|
| `id` | no | split id | read-only |
| `user` | yes (`null` or your user id) | user id | auto `PrimaryKeyRelatedField(queryset=User.objects.all(), allow_null=True)` — converts an id into a `User` object, or fails with "Invalid pk" |
| `contact` | yes (`null` or a contact id) | contact id | auto `PrimaryKeyRelatedField(queryset=Contact.objects.all(), allow_null=True)` — note: **any** contact id passes here; ownership is checked later in `TransactionSerializer.validate` |
| `amount` | yes | `"150.00"` (string) | auto `DecimalField(max_digits=10, decimal_places=2)` |
| `settled_amount` | no | `"50.00"` | read-only — settlement only changes through the settle endpoints |
| `user_name`, `contact_name` | no | text or `null` | method fields; avoid a second request just to show names |
| `remaining_amount` | no | **number** `100.0` | method field returning a `Decimal` → JSON float (see [07_DATA_FLOW_ARCHITECTURE.md](../02_SYSTEM_ARCHITECTURE/07_DATA_FLOW_ARCHITECTURE.md)) |
| `settled` | no | `true`/`false` | method field |

> **Why it matters for performance:** `obj.user.username` and `obj.contact.name` follow foreign keys. Without `prefetch_related("splits__user", "splits__contact")` in the view, each access is a separate query — the N+1 problem.

## 7. `TransactionSerializer` — structure

```python
# serializers.py:81-116 (fields and read-side methods)
class TransactionSerializer(serializers.ModelSerializer):
    splits = TransactionSplitSerializer(many=True)       # nested, writable

    payer_user_name = serializers.SerializerMethodField()
    payer_contact_name = serializers.SerializerMethodField()
    remaining_amount = serializers.SerializerMethodField()

    class Meta:
        model = Transaction
        fields = ["id", "payer_user", "payer_user_name", "payer_contact", "payer_contact_name",
                  "total_amount", "remaining_amount", "note", "transaction_datetime", "splits", "created_at"]
        read_only_fields = ["id", "created_at"]

    def get_remaining_amount(self, obj):
        return sum(split.amount - split.settled_amount for split in obj.splits.all())

    def get_payer_user_name(self, obj):
        return obj.payer_user.username if obj.payer_user else None

    def get_payer_contact_name(self, obj):
        return obj.payer_contact.name if obj.payer_contact else None
```

**Nested serializer.** `splits = TransactionSplitSerializer(many=True)` means:
- *Output:* `"splits": [ {...}, {...} ]`, each rendered by `TransactionSplitSerializer`. It reads `obj.splits.all()` — the reverse relation named by `related_name="splits"`.
- *Input:* `"splits"` must be a list of objects; each is validated by `TransactionSplitSerializer`, so `validated_data["splits"]` becomes a list of dicts with real `User`/`Contact` objects.
- *Saving:* DRF's default `create()` refuses nested writes (it raises an assertion telling you to write your own). SpendLog writes its own `create()` and `update()`.

**`remaining_amount` at transaction level** sums every split's remaining amount. Because the payer's split is auto-settled, this equals "how much others still owe on this transaction" when you paid.

`validate()`, `create()` and `update()` → [07_VALIDATION_AND_SAVE_LIFECYCLE.md](07_VALIDATION_AND_SAVE_LIFECYCLE.md).

## 8. `IndividualTransactionSerializer`

```python
# serializers.py:512-570
class IndividualTransactionSerializer(serializers.ModelSerializer):
    contact_name = serializers.CharField(source="contact.name", read_only=True)
    settled_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    remaining_amount = serializers.SerializerMethodField()

    class Meta:
        model = IndividualTransaction
        fields = ["id", "contact", "contact_name", "direction", "amount", "settled_amount",
                  "remaining_amount", "note", "transaction_datetime", "created_at"]
        read_only_fields = ["id", "contact", "contact_name", "settled_amount", "remaining_amount", "created_at"]

    def get_remaining_amount(self, obj):
        return obj.amount - obj.settled_amount

    def validate(self, data):
        user = self.context["request"].user
        contact = self.context.get("contact")

        if contact is None:
            raise serializers.ValidationError({"contact": "Contact is required."})
        if contact.owner_id != user.id:
            raise serializers.ValidationError({"contact": "You can only use your own contacts."})
        if data["amount"] <= 0:
            raise serializers.ValidationError({"amount": "Amount must be greater than zero."})
        return data
```

| Design point | Explanation |
|---|---|
| `contact` is **read-only** | The contact comes from the URL (`/contacts/<contact_id>/individual-transactions/`), not the body. The view looks it up with `owner=user`, then passes it in `context` and to `save(contact=contact)`. |
| `source="contact.name"` | A simpler alternative to a `SerializerMethodField` for a plain attribute path |
| Ownership checked again in `validate()` | Defence in depth: the view already returned 404 for foreign contacts; the serializer refuses them too if reused elsewhere (`test_foreign_contact_rejected_by_serializer`) |
| `contact.owner_id != user.id` | Compares the raw foreign-key column — **no query**. `contact.owner != user` would load the owner from the database (`test_own_contact_validates_without_queries` asserts 0 queries) |
| `direction` | Auto `ChoiceField(["lend", "borrow"])` from the model's `choices` → `"gift"` gives `"\"gift\" is not a valid choice."` (Verified (run)) |

## 9. What SpendLog does not use

| Feature | Note |
|---|---|
| `to_representation()` override | Not needed — method fields cover the extra output |
| `validate_<field>()` methods | All rules are in `validate()` |
| `HyperlinkedModelSerializer` | IDs, not URLs |
| `raise_exception=True` | Views call `is_valid()` and return `serializer.errors` themselves |
| Serializers for computed endpoints | `balance_view`, `statement_view`, `profile_balance_view` return hand-built dicts |

## Check yourself
1. What prevents a client from creating a contact owned by someone else?
2. Why does `SignupSerializer` override `create()`?
3. Where is the ownership of a split's `contact` id checked — in `TransactionSplitSerializer` or elsewhere?
4. Why does `IndividualTransactionSerializer` take the contact from `context` instead of the request body?
5. Why is `remaining_amount` a number while `amount` is a string in JSON?

## Related chapters
- [07_VALIDATION_AND_SAVE_LIFECYCLE.md](07_VALIDATION_AND_SAVE_LIFECYCLE.md)
- [08_MODELS_AND_ORM.md](08_MODELS_AND_ORM.md)
