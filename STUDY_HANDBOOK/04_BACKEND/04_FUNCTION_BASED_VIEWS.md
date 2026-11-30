# 04 — Function-Based Views

> **Module:** 04 Backend · **Source file:** [backend/accounts/views.py](../../backend/accounts/views.py) · **Prerequisites:** [03_FOUNDATION_CONCEPTS/01_PYTHON_CONCEPTS_USED.md §7 (decorators)](../03_FOUNDATION_CONCEPTS/01_PYTHON_CONCEPTS_USED.md)

Fifteen of SpendLog's eighteen views are functions decorated with `@api_view`. This chapter explains the decorator mechanics and walks through the most important ones. Every view is listed with its details in [10_BACKEND_FUNCTION_REFERENCE.md](10_BACKEND_FUNCTION_REFERENCE.md).

---

## 1. Anatomy of a function view

```python
# backend/accounts/views.py:88-100
@api_view(["GET","POST"])
@permission_classes([IsAuthenticated])
def contact_list(request):
    if request.method == 'GET':
        contacts = Contact.objects.filter(owner=request.user)
        serializer = ContactSerializer(contacts, many=True)
        return Response(serializer.data)
    elif request.method == "POST":
        serializer = ContactSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(owner=request.user)
            return Response(serializer.data, status=201)
        return Response(serializer.errors, status=400)
```

| Piece | What it is | What it does |
|---|---|---|
| `@api_view(["GET","POST"])` | A DRF decorator factory | Turns the function into a DRF view that accepts only GET and POST |
| `@permission_classes([IsAuthenticated])` | A DRF decorator factory | Attaches the list `[IsAuthenticated]` to the function |
| `def contact_list(request):` | Your function | `request` is DRF's `Request` object |
| `request.method` | `"GET"` or `"POST"` | Branch per method |
| `Response(data, status=…)` | DRF's response class | Rendered to JSON |

## 2. What `@api_view` actually does

**Concept.** DRF's real machinery lives in the `APIView` class. `@api_view` is a convenience that *generates a class* around your function.

Simplified from DRF's source *(illustrative, condensed — not SpendLog code)*:

```python
def api_view(http_method_names):
    def decorator(func):
        class WrappedAPIView(APIView):
            permission_classes = getattr(func, "permission_classes", APIView.permission_classes)
            # authentication_classes, throttle_classes … read the same way

        for method in http_method_names:               # "GET", "POST"
            def handler(self, *args, **kwargs):
                return func(*args, **kwargs)           # call YOUR function with (request, pk=…)
            setattr(WrappedAPIView, method.lower(), handler)   # creates .get() and .post()

        return WrappedAPIView.as_view()
    return decorator
```

**Runtime.** For `GET /contacts/`:

1. Django calls the generated view.
2. `APIView.dispatch` wraps Django's request in DRF's `Request`.
3. `initial()` runs **authentication** (JWT), **permissions** (`IsAuthenticated`) and throttling (none configured).
4. Only then does it look for a method named `get` on the class. It exists (generated from `"GET"`).
5. The handler calls `contact_list(request)`.
6. Your `Response` is rendered.

**Unsupported method.** `PUT /contacts/` → no `put` on the class → `http_method_not_allowed` → `405 {"detail": "Method \"PUT\" not allowed."}`. Your function never runs. Because step 3 comes first, an *anonymous* `PUT` gets **401**, and only an authenticated one gets **405** (both Verified (run)).

## 3. Why the decorator order matters

Decorators apply bottom-up:

```python
@api_view(["GET", "POST"])            # applied second: reads func.permission_classes
@permission_classes([IsAuthenticated]) # applied first: sets func.permission_classes = [IsAuthenticated]
def contact_list(request): ...
```

`@permission_classes` simply sets an attribute on the function. `@api_view` then reads that attribute while building the class. If you swapped them, `@permission_classes` would set the attribute on the *already-built* view, which DRF does not read — **the permission would silently not apply**. DRF's documentation states these decorators must come *after* (below) `@api_view`. Every SpendLog view has them in the correct order.

## 4. `IsAuthenticated` in practice

| Request | `request.user` | `IsAuthenticated` | Result |
|---|---|---|---|
| No `Authorization` header | `AnonymousUser` | fails | **401** `{"detail": "Authentication credentials were not provided."}` (Verified (run)) |
| Expired or forged token | — (authentication raises before permissions) | — | **401** `{"detail": "Given token not valid for any token type", "code": "token_not_valid", …}` |
| Valid token | `User` | passes | View runs |

Why 401 and not 403? DRF returns 401 for "not authenticated" when the first authentication class can produce a `WWW-Authenticate` header — `JWTAuthentication` can (`Bearer realm="api"`).

> **What if you forgot the decorator?** With no global default, the view would accept anonymous requests. Then `Contact.objects.filter(owner=request.user)` receives an `AnonymousUser` and Django raises `TypeError: Field 'id' expected a number but got <AnonymousUser …>` (Verified (run)) — a 500, not a data leak, but still a bug. Some views use `request.user` in ways that would fail differently, so never rely on this accident.

## 5. Walkthrough: `contact_detail` (GET, PATCH, DELETE)

```python
# views.py:102-140 (reformatted; numbered comments added)
@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def contact_detail(request, pk):
    contact = get_object_or_404(Contact, id=pk, owner=request.user)      # (1)

    if request.method == "GET":
        serializer = ContactSerializer(contact)                         # (2)
        return Response(serializer.data)

    elif request.method == "PATCH":
        serializer = ContactSerializer(contact, data=request.data, partial=True)   # (3)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=200)
        return Response(serializer.errors, status=400)

    elif request.method == "DELETE":
        if (TransactionSplit.objects.filter(contact=contact).exists()          # (4)
                or IndividualTransaction.objects.filter(contact=contact).exists()):
            return Response({"error": ("This contact cannot be deleted because "
                                       "they are part of existing transactions.")}, status=400)
        contact.delete()                                                # (5)
        return Response(status=204)
```

1. **Ownership in the lookup.** `get_object_or_404` runs `Contact.objects.get(id=pk, owner=request.user)` and raises `Http404` if nothing matches. A contact that exists but belongs to someone else does not match, so the response is identical to "does not exist". This is SpendLog's main data-isolation technique.
2. **Read.** One instance → `ContactSerializer(contact).data`.
3. **Partial update.** Passing the instance *and* `data` means "update". `partial=True` makes every field optional, which is what PATCH means.
4. **Business rule.** `.exists()` runs a cheap `SELECT … LIMIT 1`. If the contact is in any split **or has any lend/borrow entry**, deletion is refused with a readable message (the contacts page shows it in a dialog). `or` short-circuits: when the first query already finds a split, the second query never runs.
5. **Delete.** Returns 204 with no body.

> **History (F3, fixed in `646b8bd`):** step 4 used to check splits only. A contact with lend/borrow entries but no splits passed the check, then `contact.delete()` hit `on_delete=PROTECT` on `IndividualTransaction.contact` and raised `ProtectedError` → **500**. The lesson: a pre-check must cover **every** `PROTECT` relationship pointing at the model. `Contact` is referenced by `Transaction.payer_contact`, `TransactionSplit.contact` and `IndividualTransaction.contact`. The payer case needs no query of its own because a payer always has a split.

## 6. Walkthrough: `transaction_list` (GET, POST)

```python
# views.py:144-196 (reformatted; comments removed)
def get_user_transactions(user):
    return Transaction.objects.filter(
        Q(payer_user=user) | Q(payer_contact__owner=user)
    ).select_related("payer_user", "payer_contact"
    ).prefetch_related("splits__user", "splits__contact")


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def transaction_list(request):
    if request.method == "GET":
        transactions = get_user_transactions(request.user)
        serializer = TransactionSerializer(transactions, many=True)
        return Response(serializer.data)

    elif request.method == "POST":
        serializer = TransactionSerializer(data=request.data, context={"request": request})
        if serializer.is_valid():
            transaction_obj = serializer.save()
            transaction_obj = get_user_transactions(request.user).get(id=transaction_obj.id)
            return Response(TransactionSerializer(transaction_obj).data, status=201)
        return Response(serializer.errors, status=400)
```

| Step | Explanation |
|---|---|
| `Q(payer_user=user) \| Q(payer_contact__owner=user)` | "Transactions I paid, **or** that one of my contacts paid." `payer_contact__owner` follows the foreign key into the contact's `owner` column (SQL JOIN). Every transaction belongs to exactly one user through its payer, because the serializer guarantees the payer is you or your contact. |
| `select_related` / `prefetch_related` | Load everything the serializer will touch in 4 queries total. See [10_OPTIMIZATION_AND_PERFORMANCE/03_SELECT_RELATED_AND_PREFETCH_RELATED.md](../10_OPTIMIZATION_AND_PERFORMANCE/03_SELECT_RELATED_AND_PREFETCH_RELATED.md). |
| `many=True` | Serialize a list |
| `context={"request": request}` | The serializer's `validate()` needs `request.user` to check ownership of payer and participants |
| `serializer.save()` | Calls the custom `TransactionSerializer.create()` (atomic insert of transaction + splits) |
| Re-fetch with `get_user_transactions(...).get(id=…)` | The object returned by `create()` has no prefetched splits; serializing it directly would run extra queries per split. Re-fetching gives the same shape as GET at a constant cost. |
| No `order_by` | The list has no guaranteed order (F12); the frontend sorts. |

## 7. Walkthrough: `settle_split_view` (an action endpoint)

```python
# views.py:587-680 (condensed)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def settle_split_view(request, split_id):
    user = request.user
    try:
        split = TransactionSplit.objects.select_related(
            "transaction", "contact", "user",
            "transaction__payer_user", "transaction__payer_contact",
        ).get(id=split_id)
    except TransactionSplit.DoesNotExist:
        return Response({"error": "Split not found."}, status=404)

    transaction = split.transaction
    valid = (
        transaction.payer_user == user and split.contact is not None and split.contact.owner == user
    ) or (
        transaction.payer_contact is not None and transaction.payer_contact.owner == user and split.user == user
    )
    if not valid:
        return Response({"error": "You are not authorized to settle this split."}, status=403)

    remaining_amount = split.amount - split.settled_amount
    if remaining_amount <= 0:
        return Response({"error": "This split is already fully settled."}, status=400)

    complete = request.data.get("complete", False)
    if complete:
        split.settled_amount = split.amount
    else:
        amount = request.data.get("amount")
        if amount is None:
            return Response({"error": "Settlement amount is required."}, status=400)
        amount = parse_amount(amount)
        if amount is None:
            return Response({"error": "Invalid settlement amount."}, status=400)
        if amount <= 0:
            return Response({"error": "Settlement amount must be greater than zero."}, status=400)
        if amount > remaining_amount:
            return Response({"error": "Settlement amount cannot exceed the remaining amount."}, status=400)
        split.settled_amount += amount

    split.save(update_fields=["settled_amount"])
    return Response({ "message": "Split settled successfully.", "split_id": split.id, "amount": split.amount,
                      "settled_amount": split.settled_amount,
                      "remaining_amount": split.amount - split.settled_amount,
                      "settled": split.settled_amount == split.amount })
```

| Part | Teaching point |
|---|---|
| Lookup **without** an owner filter, then an explicit check | Different pattern from contacts: here a foreign split gives **403**, not 404. Splits are not owned directly — they are reachable through the transaction's payer — so the check spells out the two legal cases. |
| The two legal cases | (a) **you paid** and this split is one of **your contacts'** shares → they are paying you back; (b) **your contact paid** and this split is **your** share → you are paying them back. Settling your own share when you paid, or a contact's share of a contact-paid transaction, is refused. |
| `select_related(...)` | The authorization check touches five related objects; one JOIN query loads them all. |
| `parse_amount(amount)` | Shared helper (below). Returns a finite `Decimal`, or `None` for anything unusable. |
| Validation ladder | Missing → invalid → non-positive → too large. Each returns a specific message. |
| `save(update_fields=[...])` | Issues `UPDATE … SET settled_amount = …` for that column only. |
| Response body | The frontend does not use it — it invalidates and refetches instead. |

### The `parse_amount` helper (added in `646b8bd`)

```python
# views.py:577-584
def parse_amount(value):
    # Returns a finite Decimal, or None for anything else
    # ("abc", "NaN", "Infinity", lists, ...).
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None
    return amount if amount.is_finite() else None
```

| Line | Explanation |
|---|---|
| `Decimal(str(value))` | `str()` first, so a JSON number like `50.1` becomes `Decimal("50.1")` exactly, not the float's binary approximation. |
| `except (InvalidOperation, ValueError, TypeError)` | `Decimal("abc")` raises `decimal.InvalidOperation`, which is **not** a `ValueError`. Before this helper, each settle view caught only `(ValueError, TypeError)`, so `"abc"` crashed with a 500 (finding F4). |
| `amount.is_finite()` | `Decimal("NaN")` and `Decimal("Infinity")` parse *without* an error, but they are not amounts. Worse, `Decimal("NaN") <= 0` itself raises `InvalidOperation`, so without this line `"NaN"` would still crash at the next comparison. |
| Returns `None` instead of a `Response` | The helper only parses; each view decides what error to send. That keeps it reusable and easy to test. |

Both `settle_split_view` and `settle_individual_transaction_view` call it, so the parsing rule now lives in one place. This is the "extract repeated code" idea from [10_BACKEND_FUNCTION_REFERENCE.md §I](10_BACKEND_FUNCTION_REFERENCE.md), applied to the parsing half of the ladder.

## 8. The other function views at a glance

| View | Methods | Key idea | Details |
|---|---|---|---|
| `protected_view` | GET | Returns `{message, id, user}` for the token's user — the frontend's "who am I" | [10_BACKEND_FUNCTION_REFERENCE.md](10_BACKEND_FUNCTION_REFERENCE.md) |
| `transaction_detail` | GET, PATCH, DELETE | Same scoping as the list; PATCH uses `partial=True` and re-fetches; DELETE cascades splits | [09_FEATURE_WALKTHROUGHS/05_EDIT_AND_DELETE_TRANSACTION.md](../09_FEATURE_WALKTHROUGHS/05_EDIT_AND_DELETE_TRANSACTION.md) |
| `balance_view` | GET | `contact_ledger` + tab filter + `ledger_balance` | [09_FEATURE_WALKTHROUGHS/08_CONTACT_BALANCE_AND_LEDGER.md](../09_FEATURE_WALKTHROUGHS/08_CONTACT_BALANCE_AND_LEDGER.md) |
| `settle_contact_view` | POST | Bulk `UPDATE … SET settled_amount = amount` inside `atomic()` | [09_FEATURE_WALKTHROUGHS/09_SETTLE_NET_BALANCE.md](../09_FEATURE_WALKTHROUGHS/09_SETTLE_NET_BALANCE.md) |
| `statement_view` | GET | Validates `status`, `from`, `to`; filters ledger rows | [09_FEATURE_WALKTHROUGHS/11_SHARE_STATEMENT.md](../09_FEATURE_WALKTHROUGHS/11_SHARE_STATEMENT.md) |
| `profile_balance_view` | GET | Nets every open item per contact; sorts by size | [09_FEATURE_WALKTHROUGHS/10_PROFILE_BALANCE_AND_PENDING_SETTLEMENTS.md](../09_FEATURE_WALKTHROUGHS/10_PROFILE_BALANCE_AND_PENDING_SETTLEMENTS.md) |
| `unsettle_split_view` | POST | Same authorization as settle; sets `settled_amount = 0` | [09_FEATURE_WALKTHROUGHS/06_SETTLE_A_SPLIT.md](../09_FEATURE_WALKTHROUGHS/06_SETTLE_A_SPLIT.md) |
| `individual_transaction_list` | GET, POST | Contact looked up with `owner=user` (404 otherwise); serializer gets the contact through `context` | [09_FEATURE_WALKTHROUGHS/07_INDIVIDUAL_LEND_BORROW.md](../09_FEATURE_WALKTHROUGHS/07_INDIVIDUAL_LEND_BORROW.md) |
| `settle/unsettle/delete_individual_transaction_view` | POST/POST/DELETE | Lookup with `contact__owner=user` (404 otherwise) | same |

## Check yourself
1. Draw the class that `@api_view(["GET", "PATCH", "DELETE"])` generates for `contact_detail`.
2. What happens if you swap the two decorators on `contact_list`?
3. Why does a foreign contact give 404 but a foreign split give 403?
4. Why does `transaction_list` re-fetch after `save()`?
5. Which two situations allow settling a split?

## Related chapters
- [05_CLASS_BASED_VIEWS_AND_APIVIEW.md](05_CLASS_BASED_VIEWS_AND_APIVIEW.md)
- [09_REQUEST_RESPONSE_HANDLING.md](09_REQUEST_RESPONSE_HANDLING.md)
- [05_AUTHENTICATION_AND_SECURITY/08_USER_OWNERSHIP_AND_DATA_ISOLATION.md](../05_AUTHENTICATION_AND_SECURITY/08_USER_OWNERSHIP_AND_DATA_ISOLATION.md)
