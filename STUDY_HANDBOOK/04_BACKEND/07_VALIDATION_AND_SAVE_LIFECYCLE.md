# 07 — Validation and Save Lifecycle (`TransactionSerializer`)

> **Module:** 04 Backend · **Source:** [serializers.py:118-510](../../backend/accounts/serializers.py#L118-L510) · **Read time:** 60 minutes · **Prerequisites:** [06_SERIALIZERS.md](06_SERIALIZERS.md)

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

### 2.2 Payer rules (and a positive total)

```python
    # serializers.py:148-151 — added in 646b8bd
    if total_amount <= 0:
        raise serializers.ValidationError({"total_amount": "Total amount must be greater than zero."})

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
| Total must be greater than zero | A ₹0 or negative expense means nothing. `DecimalField` happily stores `-100.00`, so the serializer has to refuse it. Because the check uses the *effective* total, a PATCH that omits `total_amount` re-checks the stored value. (Added in `646b8bd`; finding F20.) |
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

        # Zero is allowed: a payer can cover others without a share.
        if split_amount < 0:                          # added in 646b8bd
            raise serializers.ValidationError({"splits": "Split amounts cannot be negative."})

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
| `split_amount < 0` (not `<= 0`) | Negative shares are refused: before `646b8bd`, splits of you 150 / alice −50 summed to 100 and were saved, giving a meaningless "you owe alice ₹50" from her own expense. **Zero is allowed on purpose**: "I paid ₹100 for alice" is you 0 / alice 100, and the payer must still appear in the splits (rule 2.4). |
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
# serializers.py:242-268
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
    H -- no --> I{"for each settled participant<br/>(original payer always skipped)"}
    I -- "missing" --> X4["400 cannot remove settled participant"]
    I -- "amount changed" --> X5["400 settled participant's amount cannot change"]
    I -- "present, same amount" --> J["save transaction fields"]
    F -- no --> J
    J --> K{"splits sent?"}
    K -- no --> Z["return instance"]
    K -- yes --> L["reconcile each incoming split"]
    L --> M["delete removed splits with settled_amount == 0,<br/>or the old payer after a payer change"]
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

### 4.3 Locking settled participants

```python
# serializers.py:368-395
for key, existing_split in existing_splits.items():

    # The original payer's settlement is automatic, so their
    # amount stays editable (and a payer change is handled
    # separately below).
    if key == original_payer_key:
        continue

    if existing_split.settled_amount > 0:
        incoming_split = incoming_splits.get(key)

        if incoming_split is None:
            raise serializers.ValidationError({"splits": "A participant with settlement activity cannot be removed."})

        if incoming_split["amount"] != existing_split.amount:
            raise serializers.ValidationError({"splits": f"Amount for an already-settled participant cannot be changed. ..."})
```

| Line | Explanation |
|---|---|
| `if key == original_payer_key: continue` | The payer's split looks "settled" (`settled_amount == amount`), but that settlement is automatic. Skipping it keeps the payer's amount editable, which matches the edit modal's rule `isLocked = settled_amount > 0 && !isOriginalPayer`. |
| `incoming_split is None` | Someone who already paid back cannot vanish from the bill. |
| `incoming_split["amount"] != existing_split.amount` | Someone who already paid back keeps the share they paid against. Both values are `Decimal`, so `Decimal("10")` and `Decimal("10.00")` compare equal. |

Because these checks run **before** anything is saved, and inside `transaction.atomic()`, a 400 here leaves the database untouched.

### 4.4 Reconciling splits

For each incoming split, exactly one branch applies:

| Case | Condition | Action |
|---|---|---|
| New participant | `existing_split is None` | `create()` with `settled_amount = amount` if this is the new payer, else 0 |
| Old payer during a payer change | `payer_changed and key == original_payer_key` | Keep the row; set `amount` = incoming, `settled_amount = 0` (loses auto-settlement, now owes) |
| Payer (new or unchanged) | `key == new_payer_key` | Set `amount` and `settled_amount` to the incoming amount (stays auto-settled) |
| Unsettled participant | `existing_split.settled_amount == 0` | Update `amount` |
| Settled non-payer participant | none of the above | Nothing to write: §4.3 already guaranteed the incoming amount equals the stored one |

Then every existing split **not** in the incoming list is deleted if either:

```python
# serializers.py:498-508
# The old payer's settlement was automatic, not real,
# so a removed old payer is deleted like an unsettled one.
if key not in incoming_splits:
    if (
        existing_split.settled_amount == 0
        or (payer_changed and key == original_payer_key)
    ):
        existing_split.delete()
```

- its `settled_amount == 0` (nobody has paid anything against it), **or**
- it is the **old payer after a payer change**. Their `settled_amount` is still the automatic one at this point, and a payer change is only possible when no real settlement exists (§4.2), so deleting it loses no repayment history.

Settled non-payer participants never reach this loop missing from the request, because §4.3 already returned a 400 for them.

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
| F1 | You paid 30; alice 10 settled 5; bob 10 | You 5, alice **15**, bob 10 (sums to 30) | Before `646b8bd`: **200**, but alice stayed at **10**, so stored splits summed to **25 ≠ 30**. Now: **400** "Amount for an already-settled participant cannot be changed." |
| F18 | You paid 20; alice 10; no settlement | Payer → alice, splits = only alice 20 | Before `646b8bd`: **200**, but your old split (10, settled 10) was **not** deleted, so stored splits summed to **30 ≠ 20**. Now: **200** with exactly one split (alice 20, settled 20). |
| F20 | (create) | You 150, alice **−50**, total 100 | Before `646b8bd`: **201**. Now: **400** `{"splits": ["Split amounts cannot be negative."]}` |
| F20 | (create) | You 0, alice 0, total **0** | Now: **400** `{"total_amount": ["Total amount must be greater than zero."]}` |
| — | (create) | You **0**, alice 100 (you covered her) | **201**, a zero share is allowed |

The "now" results are pinned by `DataIntegrityRegressionTests` in [tests.py:762](../../backend/accounts/tests.py#L762) (Verified (run), 42 tests OK).

### Why F1 happened: unreachable code (fixed in `646b8bd`)

This is worth studying because it is a classic Python bug that no error message ever reveals. Before the fix the code read:

```python
# serializers.py before 646b8bd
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

The second `raise` was meant to run when the incoming amount differs from the stored one, but it was indented inside the `if incoming_split is None:` block, directly after another `raise`, so it could never execute. Then the reconcile step skipped settled participants. The request succeeded, the amount was silently ignored, and the "splits sum to total" invariant (which `validate()` had checked against the *incoming* amounts) no longer held in the database. The edit modal hid this in the UI by making settled participants read-only.

**The fix** gave the second `raise` its own condition at the right indentation: `if incoming_split["amount"] != existing_split.amount:` (§4.3). Simply un-indenting it would have exposed a second problem. The loop used to skip the original payer only *during a payer change*, so with the check live it also locked the **payer's** auto-settled amount. The existing test `test_patch_response_reflects_new_and_removed_splits` caught that (it edits the payer's amount 10 → 20). That is why the skip became `if key == original_payer_key: continue` for every edit.

> **Lesson:** a `raise` (or `return`) ends a block. Any line after it *in the same block* is dead code. Linters such as Ruff and Pylint flag this as "unreachable code".

### Why F18 happened (fixed in `646b8bd`)

The removal step only deleted splits with `settled_amount == 0`. The old payer's split still carried its auto-settlement at that point (the reset to 0 only happens in the reconcile branch, which runs only when the old payer *is* in the incoming list). The fix adds `or (payer_changed and key == original_payer_key)` to the delete condition (§4.4).

## 6. Error shapes differ by where they are raised

| Raised in | JSON shape | Example |
|---|---|---|
| Field validation or `validate()` | value is a **list** | `{"splits": ["The payer must appear exactly once in the splits."]}` |
| `update()` / `create()` (during `save()`) | value is a **string** | `{"total_amount": "The transaction total cannot be changed after settlement activity."}` |

The edit modal's `apiError()` helper ([EditTransactionModel.tsx:137](../../frontend/components/transactions/EditTransactionModel.tsx#L137)) handles strings, arrays and objects, so both display correctly. Code that assumes `data.field[0]` (like the signup page) would show only the first *character* of a string error.

## 7. Practical exercise

F1 is fixed and pinned by `test_settled_participant_amount_cannot_change`. To see what a regression test is worth:

1. Read that test and `test_old_payer_removed_on_payer_change` in `DataIntegrityRegressionTests`. Note the helper `assert_splits_match_total()`: it checks the **database**, not just the response.
2. On a scratch branch, indent the `if incoming_split["amount"] != ...` block back under `if incoming_split is None:` (re-creating the dead code).
3. Run `USE_SUPABASE=False python manage.py test accounts` and watch exactly that test fail.
4. Now change `if key == original_payer_key:` back to `if payer_changed and key == original_payer_key:`. Which *older* test fails, and why? (Answer in the "Why F1 happened" section above.)
5. Discard the branch.

## Related chapters
- [09_FEATURE_WALKTHROUGHS/03_CREATE_SPLIT_TRANSACTION.md](../09_FEATURE_WALKTHROUGHS/03_CREATE_SPLIT_TRANSACTION.md)
- [09_FEATURE_WALKTHROUGHS/05_EDIT_AND_DELETE_TRANSACTION.md](../09_FEATURE_WALKTHROUGHS/05_EDIT_AND_DELETE_TRANSACTION.md)
- [14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md](../14_APPENDICES/06_KNOWN_ISSUES_AND_OBSERVATIONS.md)
