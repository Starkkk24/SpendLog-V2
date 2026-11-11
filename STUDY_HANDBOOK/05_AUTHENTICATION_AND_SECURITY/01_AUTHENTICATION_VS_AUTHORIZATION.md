# 01 — Authentication vs Authorization

> **Module:** 05 Authentication & Security · **Read time:** 15 minutes

Two words that are often confused, and SpendLog uses both on almost every request.

---

## 1. The distinction

| | **Authentication** | **Authorization** |
|---|---|---|
| Question | *Who are you?* | *What are you allowed to do?* |
| Analogy | Showing your ID at the door | Which rooms your badge opens |
| Fails with | **401 Unauthorized** (badly named — it means "unauthenticated") | **403 Forbidden** or, in SpendLog, often **404 Not Found** |
| SpendLog mechanism | Password check at login (`authenticate()`); JWT signature check on every request (`JWTAuthentication`) | `IsAuthenticated`; ownership filters in queries; the explicit split check |

## 2. Both, on one real request

`POST /transaction-splits/7/settle/ {"amount": 50}`:

```mermaid
flowchart TD
    A["Request with Authorization: Bearer &lt;token&gt;"] --> B{"Authentication<br/>JWTAuthentication:<br/>valid signature? not expired?"}
    B -- no --> R1["401 token_not_valid"]
    B -- yes --> C["request.user = User #1"]
    C --> D{"Authorization step 1<br/>IsAuthenticated"}
    D -- no --> R2["401 not provided"]
    D -- yes --> E["Load split 7"]
    E --> F{"Authorization step 2<br/>Is user #1 a party to this split?"}
    F -- no --> R3["403 not authorized to settle this split"]
    F -- yes --> G{"Business validation<br/>amount ≤ remaining?"}
    G -- no --> R4["400"]
    G -- yes --> H["200 settled"]
```

**What to notice:** authentication happens once, in a reusable class. Authorization happens in layers, and the last layer — "is this *your* split?" — is specific to each endpoint. That is where most real-world security bugs live, and why SpendLog's tests check foreign-user access explicitly.

## 3. SpendLog's authorization rules in one table

| Resource | Rule | How it is enforced |
|---|---|---|
| Any domain endpoint | Must be logged in | `@permission_classes([IsAuthenticated])` |
| A contact | Must be yours | `owner=request.user` in the lookup → 404 |
| A transaction | You paid it, or one of your contacts paid it | `get_user_transactions(user)` → 404 |
| Transaction payer (input) | You, or your contact | `TransactionSerializer.validate` → 400 |
| Transaction participants (input) | You, or your contacts | `TransactionSerializer.validate` → 400 |
| A split (settle/unsettle) | You paid and it is your contact's share, or your contact paid and it is your share | Explicit check → 403 |
| An individual transaction | Its contact is yours | `contact__owner=user` in the lookup → 404 |
| Login, signup, refresh, logout | Anyone | No permission class (DRF default `AllowAny`) |
| Admin site | Staff users | Django admin's own session login |

## 4. Common misconception: "the frontend hides it, so it's secure"

The frontend never shows another user's data — but that is not why it is safe. Anyone can send HTTP requests with curl, Postman or a script, using their own valid token and *any* ids. Only the backend rules above stop them. Example the tests prove: a valid user requesting `/contacts/<someone-else's-id>/balance/` gets the same 404 as for a non-existent id, with no data in the body.

Frontend checks exist for **user experience** (don't show buttons that would fail). Backend checks exist for **security**. Chapters [06_BACKEND_API_PROTECTION.md](06_BACKEND_API_PROTECTION.md) and [07_FRONTEND_ROUTE_PROTECTION.md](07_FRONTEND_ROUTE_PROTECTION.md) treat them separately on purpose.

## Check yourself
1. Is "wrong password at login" an authentication or authorization failure? What status does SpendLog return?
2. Why does SpendLog return 404, not 403, for another user's contact?
3. Which authorization check is not done by a query filter, and why?

## Related chapters
- [08_USER_OWNERSHIP_AND_DATA_ISOLATION.md](08_USER_OWNERSHIP_AND_DATA_ISOLATION.md)
