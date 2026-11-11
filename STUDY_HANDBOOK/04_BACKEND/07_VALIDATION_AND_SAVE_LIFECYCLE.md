# 07 — Validation and Save Lifecycle (`TransactionSerializer`)

> **Module:** 04 Backend · **Source:** [serializers.py:118-490](../../backend/accounts/serializers.py#L118-L490) · **Read time:** 60 minutes · **Prerequisites:** [06_SERIALIZERS.md](06_SERIALIZERS.md)

`TransactionSerializer.validate()`, `create()` and `update()` hold SpendLog's most important business rules. This chapter goes through them block by block, then tests them against real scenarios that were run during the audit.

---

## 1. Where each method runs

```mermaid
sequenceDiagram
    participant V as transaction_list / transaction_detail
    participant S as TransactionSerializer
    participant DB as Database
    V->>S: TransactionSerializer(instance?, data, partial?, context={"request"})
    V->>S: is_valid()
    S->>S: field validation (incl. each nested split; PK lookups)
    S->>S: validate(data)  ← rules that need several fields
    alt invalid
        S-->>V: errors → 400
    else valid
        V->>S: save()
        alt POST (no instance)
            S->>DB: create(): atomic INSERT transaction + bulk INSERT splits
        else PATCH (instance)
            S->>DB: update(): settlement locks, then atomic UPDATE + split reconcile
            Note over S,DB: update() can still raise ValidationError → 400
        end
    end
```

Two things to notice:
1. `validate()` handles **both** POST and PATCH. It uses `self.instance` (the existing transaction, or `None`) to fill in fields a PATCH did not send.
2. Some rules — the settlement locks — live in **`update()`**, not `validate()`, because they compare old and new state. A `ValidationError` raised inside `save()` is still turned into a 400 by DRF's exception handler.

## 2. `validate()` block by block

### 2.1 Work out the effective values

```python
# serializers.py:118-146
def validate(self, data):
    user = self.context["request"].user

    payer_fields_submitted = ("payer_user" in data or "payer_contact" in data)

    if self.instance and not payer_fields_submitted:
        payer_user = self.instance.payer_user
        payer_contact = self.instance.payer_contact
    else:
        payer_user = data.get("payer_user")
        payer_contact = data.get("payer_contact")

    splits = data.get("splits")
    if splits is None and self.instance:
        splits = self.instance.splits.all()
    else:
        splits = splits or []

    if "total_amount" in data:
        total_amount = data["total_amount"]
    elif self.instance:
        total_amount = self.instance.total_amount
    else:
        raise serializers.ValidationError({"total_amount": "This field is required."})
```

| Variable | POST | PATCH that omits the field |
|---|---|---|
| `payer_user`, `payer_contact` | from `data` | from `self.instance` |
| `splits` | `data["splits"]` (list of dicts) | `self.instance.splits.all()` (model objects!) |
| `total_amount` | `data["total_amount"]` | `self.instance.total_amount` |

This is what lets `PATCH {"note": "renamed"}` pass every rule using the stored values (Verified (run), scenario D below).

### 2.2 Payer rules

```python
    # Exactly one payer
    if bool(payer_user) == bool(payer_contact):
        raise serializers.ValidationError("Exactly one of payer_user or payer_contact must be provided.")

    # User can only select themselves as payer
    if payer_user and payer_user != user:
        raise serializers.ValidationError({"payer_user": "You can only select yourself."})

    # Contact payer must belong to current user
    if payer_contact and payer_contact.owner_id != user.id:
        raise serializers.ValidationError({"payer_contact": "You can only use your own contacts."})
```

| Rule | Why |
|---|---|
| Exactly one payer | The model allows both or neither to be `NULL`; the serializer is the only guard (no DB `CheckConstraint`). A non-dict error goes under `non_field_errors`. |
| User payer must be you | You cannot record another *user* as having paid — users are private accounts |
| Contact payer must be yours | Foreign contact ids are rejected (`test_foreign_contact_rejected_as_payer` expects exactly `{"payer_contact": ["You can only use your own contacts."]}`) |

### 2.3 Participant rules (loop over splits)

```python
    split_total = 0
    participants = set()

    for split in splits:
        if isinstance(split, TransactionSplit):      # PATCH without splits: model objects
            split_user = split.user
            split_contact = split.contact
            split_amount = split.amount
        else:                                         # submitted: validated dicts
            split_user = split.get("user")
            split_contact = split.get("contact")
            split_amount = split["amount"]

        if bool(split_user) == bool(split_contact):
            raise serializers.ValidationError({"splits": "Each split must have exactly one user or contact."})

        if split_user:
            if split_user != user:
                raise serializers.ValidationError({"splits": "You can only use yourself as a user participant."})
            participant_key = f"user:{split_user.id}"
        else:
            if split_contact.owner_id != user.id:
                raise serializers.ValidationError({"splits": "You can only use your own contacts."})
            participant_key = f"contact:{split_contact.id}"

        if participant_key in participants:
            raise serializers.ValidationError({"splits": "A participant cannot appear more than once."})

        participants.add(participant_key)
        split_total += split_amount
```

| Technique | Explanation |
|---|---|
| `isinstance(split, TransactionSplit)` | The same loop handles stored splits (objects) and submitted ones (dicts) |
| `participant_key` strings | `"user:1"` and `"contact:1"` must not collide even though both ids are 1, so the type is part of the key |
| `set()` for duplicates | `in` on a set is fast and clear |
| `split_total += split_amount` | Sums `Decimal`s exactly |

### 2.4 Payer must participate; totals must match

```python
    payer_key = (f"user:{payer_user.id}" if payer_user else f"contact:{payer_contact.id}")

    if payer_key not in participants:
        raise serializers.ValidationError({"splits": "The payer must appear exactly once in the splits."})

    if split_total != total_amount:
        raise serializers.ValidationError({"splits": "The total of all split amounts must equal the transaction total."})

    return data
```

The payer must have a share so the auto-settlement in `create()` has a split to settle. `split_total != total_amount` compares two `Decimal`s — `Decimal("150.00") * 3 == Decimal("450.00")` is exactly true, unlike floats.

> **Watch out (F8):** the create modal lets you pick a contact as payer without adding them as a participant. The backend correctly answers 400 `{"splits": ["The payer must appear exactly once in the splits."]}` (Verified (run)), but the modal only `console.error`s it, so the user sees nothing happen.

## 3. `create()` — atomic insert with auto-settlement

```python
# serializers.py:231-257
def create(self, validated_data):
    splits_data = validated_data.pop("splits")

    payer_user = validated_data.get("payer_user")
    payer_contact = validated_data.get("payer_contact")

    with transaction.atomic():
        transaction_obj = Transaction.objects.create(**validated_data)

        TransactionSplit.objects.bulk_create([
            TransactionSplit(
                transaction=transaction_obj,
                settled_amount=split_data["amount"]
                if (
                    (payer_user is not None and split_data.get("user") == payer_user)
                    or
                    (payer_contact is not None and split_data.get("contact") == payer_contact)
                )
                else 0,
                **split_data
            )
            for split_data in splits_data
        ])

    return transaction_obj
```

| Line | Explanation |
|---|---|
| `validated_data.pop("splits")` | Remove the nested list; `Transaction` has no `splits` column, so `create(**validated_data)` would fail with it in |
| `with transaction.atomic():` | One database transaction. If `bulk_create` fails, the `Transaction` insert is rolled back |
| `Transaction.objects.create(**validated_data)` | `INSERT` the transaction; returns the object with its new `id` |
| List comprehension of unsaved `TransactionSplit(...)` objects | Build every split in memory first |
| `settled_amount = amount if this split is the payer's else 0` | **Auto-settlement**: the payer does not owe themselves |
| `bulk_create([...])` | One `INSERT` for all splits instead of one per split. It does not call each object's `save()` (SpendLog has no custom `save()` or signals, so nothing is skipped) |
| `return transaction_obj` | Becomes `serializer.instance`; the view then re-fetches it with prefetching |

## 4. `update()` — settlement-aware editing

`update()` is about 230 lines. Its structure:

```mermaid
flowchart TD
    A["pop splits (may be None)"] --> B["compute original_payer_key, new_payer_key,<br/>payer_changed, total_amount_changed"]
    B --> C["BEGIN atomic"]
    C --> D["existing_splits = {key: split}"]
    D --> E{"real settlement exists?<br/>(any non-payer split with settled_amount > 0)"}
    E -- "yes + total changed" --> X1["400 total_amount locked"]
    E -- "yes + payer changed" --> X2["400 payer locked"]
    E -- otherwise --> F{"splits sent?"}
    F -- yes --> G["incoming_splits = {key: data}"]
    G --> H{"payer changed and new payer missing?"}
    H -- yes --> X3["400 new payer must appear"]
    H -- no --> I{"any settled participant missing?<br/>(old payer skipped on payer change)"}
    I -- yes --> X4["400 cannot remove settled participant"]
    I -- no --> J["save transaction fields"]
    F -- no --> J
    J --> K{"splits sent?"}
    K -- no --> Z["return instance"]
    K -- yes --> L["reconcile each incoming split"]
    L --> M["delete removed splits with settled_amount == 0"]
    M --> Z
```

### 4.1 Keys and flags

```python
original_payer_key = (("user", instance.payer_user_id) if instance.payer_user_id
                      else ("contact", instance.payer_contact_id))
...
payer_changed = new_payer_key != original_payer_key
total_amount_changed = ("total_amount" in validated_data
                        and validated_data["total_amount"] != instance.total_amount)
```

Keys here are tuples like `("user", 1)` or `("contact", 4)` — same idea as the strings in `validate()`.

### 4.2 "Real" settlement

```python
real_settlement_exists = any(
    split.settled_amount > 0 and key != original_payer_key
    for key, split in existing_splits.items()
)
```

The payer's split is always "settled" (auto-settlement), so it is excluded. Real settlement means *someone else has paid back something*. Once that is true, the money already exchanged would become meaningless if the total or payer changed, so both are locked.

### 4.3 Reconciling splits

For each incoming split, exactly one branch applies:

| Case | Condition | Action |
|---|---|---|
| New participant | `existing_split is None` | `create()` with `settled_amount = amount` if this is the new payer, else 0 |
| Old payer during a payer change | `payer_changed and key == original_payer_key` | Keep the row; set `amount` = incoming, `settled_amount = 0` (loses auto-settlement, now owes) |
| Payer (new or unchanged) | `key == new_payer_key` | Set `amount` and `settled_amount` to the incoming amount (stays auto-settled) |
| Unsettled participant | `existing_split.settled_amount == 0` | Update `amount` |
| Settled non-payer participant | none of the above | **Nothing happens** (see F1) |

Then every existing split **not** in the incoming list is deleted — but only if its `settled_amount == 0`.

## 5. Scenarios run during the audit

All run against an in-memory SQLite database through `PATCH /transactions/<id>/` (Verified (run)).

| # | Starting state | Request | Result |
|---|---|---|---|
| B | You paid 20; alice owes 10, has settled 4 | Change total to 30 | **400** `{"total_amount": "The transaction total cannot be changed after settlement activity."}` |
| C | Same | Remove alice | **400** `{"splits": "A participant with settlement activity cannot be removed."}` |
| D | Same | `{"note": "renamed"}` only | **200**, note changed; other rules re-checked with stored values |
| E | Same | Change payer to alice | **400** `{"payer": "The payer cannot be changed after settlement activity."}` |
| F | You paid 20; no settlement | Payer → bob, bob not in splits | **400** `{"splits": ["The payer must appear exactly once in the splits."]}` (from `validate()`) |
| G | You paid 20; no settlement | Payer → alice, both stay | **200**: you 10 / settled **0** (now owe), alice 10 / settled **10** (auto) |
| F1 | You paid 30; alice 10 settled 5; bob 10 | You 5, alice **15**, bob 10 (sums to 30) | **200**, but alice stays at **10** → stored splits sum to **25 ≠ 30** |
| F18 | You paid 20; alice 10; no settlement | Payer → alice, splits = only alice 20 | **200**, but your old split (10, settled 10) is **not** deleted → stored splits sum to **30 ≠ 20** |

### Why F1 happens — unreachable code

```python
# serializers.py:363-381
if existing_split.settled_amount > 0:
    incoming_split = incoming_splits.get(key)

    if incoming_split is None:
        raise serializers.ValidationError({
            "splits": ("A participant with settlement activity "
                       "cannot be removed.")
        })

        raise serializers.ValidationError({          # ← unreachable: indented under the
            "splits": (                              #   "is None" branch, after a raise
                f"Amount for an already-settled participant cannot be changed. "
                ...
```

The second `raise` was meant to run when the incoming amount differs from the stored one, but it is indented inside the `if incoming_split is None:` block, directly after another `raise`, so it can never execute. Then the reconcile step skips settled participants. The request succeeds, the amount is silently ignored, and the "splits sum to total" invariant — which `validate()` checked against the *incoming* amounts — no longer holds in the database. The edit modal prevents this in the UI by making settled participants read-only.

*A minimal fix (suggestion, not applied):* dedent the block and guard it with `if incoming_split["amount"] != existing_split.amount:`.

### Why F18 happens

The removal step only deletes splits with `settled_amount == 0`. The old payer's split still carries its auto-settlement at that point (the reset to 0 only happens in the reconcile branch, which runs only when the old payer *is* in the incoming list). *Suggested fix:* in the removal loop, also delete the old payer's split when `payer_changed` and its only settlement is the auto-settlement.

## 6. Error shapes differ by where they are raised

| Raised in | JSON shape | Example |
|---|---|---|
| Field validation or `validate()` | value is a **list** | `{"splits": ["The payer must appear exactly once in the splits."]}` |
| `update()` / `create()` (during `save()`) | value is a **string** | `{"total_amount": "The transaction total cannot be changed after settlement activity."}` |

The edit modal's `apiError()` helper ([EditTransactionModel.tsx:137](../../frontend/components/transactions/EditTransactionModel.tsx#L137)) handles strings, arrays and objects, so both display correctly. Code that assumes `data.field[0]` (like the signup page) would show only the first *character* of a string error.

## 7. Practical exercise

On a scratch branch, write a test that reproduces F1:

1. Create a transaction you paid (30) with alice 10 (settled 5) and bob 10.
2. PATCH with alice 15, you 5, bob 10.
3. Assert the response is 400 — the test fails today.
4. Fix the unreachable block and watch it pass. Run the full suite to check nothing else broke.

## Related chapters
- [09_FEATURE_WALKTHROUGHS/03_CREATE_SPLIT_TRANSACTION.md](../09_FEATURE_WALKTHROUGHS/03_CREATE_SPLIT_TRANSACTION.md)
- [09_FEATURE_WALKTHROUGHS/05_EDIT_AND_DELETE_TRANSACTION.md](../09_FEATURE_WALKTHROUGHS/05_EDIT_AND_DELETE_TRANSACTION.md)
- [14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md](../14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md)
