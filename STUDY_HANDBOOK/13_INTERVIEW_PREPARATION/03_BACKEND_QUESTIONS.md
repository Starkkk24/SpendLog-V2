# 03 — Backend Questions (Django / DRF)

> **Module:** 13 Interview Preparation · Each answer points at the real code. Try answering before reading.

---

### Beginner

**Q1. What is the difference between a Django project and an app? Which is which in SpendLog?**
The project (`backend/backend/`) is configuration: settings, root URLs, WSGI. An app (`backend/accounts/`) is a package of models, views and serializers. SpendLog has one app holding both auth and all money logic.

**Q2. What does `@api_view(["GET", "POST"])` do?**
It wraps the function in a DRF `APIView` that only allows those methods (others get 405), parses the body into `request.data`, runs authentication and permissions, and lets the function return a DRF `Response`.

**Q3. What is a serializer?**
It converts model objects to JSON-ready data and validates incoming data. In SpendLog `TransactionSerializer` also enforces the business rules and creates the transaction with its splits.

**Q4. Why `serializer.save(owner=request.user)` for contacts?**
The owner must come from the authenticated user, not the request body. `owner` is read-only in the serializer, and the view injects it at save time.

**Q5. What does `get_object_or_404(Contact, id=pk, owner=request.user)` do?**
Runs one query for that id *and* owner; raises 404 if nothing matches. Another user's contact is therefore indistinguishable from a missing one.

### Intermediate

**Q6. Walk through `TransactionSerializer.validate`.**
It works out effective values (using `self.instance` for PATCHes), then checks: exactly one payer; a user payer must be you; a contact payer must be yours; each split has exactly one participant, who must be you or your contact; no duplicates (a set of `"user:1"`/`"contact:4"` keys); the payer appears in the splits; the split amounts sum exactly (Decimal) to the total. [Details](../04_BACKEND/07_VALIDATION_AND_SAVE_LIFECYCLE.md)

**Q7. Why is `create()` wrapped in `transaction.atomic()`?**
It inserts a transaction and then its splits. If the split insert failed without atomicity, a transaction would exist with no or partial splits. `atomic()` rolls both back.

**Q8. Why does the transaction view re-fetch the object after `save()`?**
The object returned by `create()`/`update()` has no prefetched relations (and after update a *stale* prefetch). Re-fetching through `get_user_transactions()` returns the same shape as GET in a constant 4 queries.

**Q9. Why are some views classes and most functions?**
The three auth views were written first in the class style. The rest are function views because each has custom logic (ownership, settlement rules, computed balances) that would need many overrides in generic views. Contacts would fit a `ModelViewSet` well.

**Q10. How does DRF decide between 401 and 403?**
Unauthenticated → `NotAuthenticated`; DRF returns 401 when the first authentication class provides a `WWW-Authenticate` header (JWT does), else 403. SpendLog's explicit split check returns 403 on purpose.

**Q11. Why does `@permission_classes` have to be below `@api_view`?**
It only sets an attribute on the function; `api_view` reads it while building the class. Above it, the attribute lands on the finished view and is ignored.

### Advanced

**Q12. Explain the settlement locks in `update()`.**
"Real settlement" = any non-payer split with `settled_amount > 0`. If present, changing the total or the payer raises; removing a settled participant raises. Payer changes move the auto-settlement from the old payer to the new one. A settled participant's amount is also locked. That check was once unreachable code, so changes were silently ignored (F1), and dropping the old payer during a payer change left its split behind (F18). I found both with probes, pinned them with regression tests and fixed them. As a next step I'd re-validate the stored sum at the end of the atomic block, so any *future* path that breaks the invariant fails loudly.

**Q13. How is the balance computed, and why not store it?**
`contact_ledger` gathers splits that create a debt between you and the contact plus personal entries, signs them (+ they owe you, − you owe them), and `ledger_balance` sums the unsettled parts. Storing it would need updates on every create/edit/delete/settle and could drift; computing is always correct, and the query count is constant.

**Q14. What happens with concurrent settlements of the same split?**
The view reads `settled_amount`, adds in Python and saves — two requests could both pass the "≤ remaining" check and over-settle. Fix: a conditional `UPDATE … SET settled_amount = settled_amount + x WHERE id = … AND settled_amount + x <= amount`, or `select_for_update()` inside `atomic()`.

**Q15. How would you change the schema to enforce "exactly one payer" in the database?**
A `CheckConstraint` with XOR on the two nullable FKs (`Q(payer_user__isnull=True) ^ Q(payer_contact__isnull=True)`), plus a data audit migration first.

## Related chapters
- [04_BACKEND](../04_BACKEND/01_DJANGO_PROJECT_STRUCTURE.md)
