# Feature 02 — Contact Management

> **Source files:** [contacts/page.tsx](../../frontend/app/%28main%29/contacts/page.tsx), [services/contacts.ts](../../frontend/services/contacts.ts), [views.py:88-140](../../backend/accounts/views.py#L88-L140), [serializers.py:33-37](../../backend/accounts/serializers.py#L33-L37), [models.py:6-24](../../backend/accounts/models.py#L6-L24)

## 1. Feature overview
Users keep a private list of people they share money with: add, search, sort, rename and delete contacts. A contact who appears in any transaction cannot be deleted.

## 2. User perspective
- **Contacts** tab: list with avatars, a search box and a sort button (A→Z, Z→A); "Contacts · N" count.
- **Create contact** floating button → bottom sheet with a name field.
- Pencil icon → inline rename with ✓ / ✕.
- Trash icon → "Delete Contact?" dialog; if blocked, a "Cannot Delete Contact" dialog explains why.
- Tap a row → the contact's balance page.
- Contacts can also be created from inside the transaction modals ("+ New contact").

## 3. Why the feature exists
Every split participant and every lend/borrow entry refers to a contact. Contacts make names consistent and let balances be computed per person.

## 4. Business logic
| Rule | Enforced by |
|---|---|
| Contacts belong to one user and are invisible to others | `owner=request.user` in every query |
| Name required, ≤ 100 characters, trimmed | Frontend `trim()` + DRF `CharField` |
| Unique name per user | Database `unique_contact_per_owner` (500 on violation — F2) |
| Cannot delete a contact used in a split | View check → 400 with a message |
| Cannot delete a contact with lend/borrow entries | View check → 400 with the same message (since `646b8bd`; before that, database `PROTECT` → **500**, F3) |

## 5. Frontend implementation
| Piece | Detail |
|---|---|
| Query | `useQuery<Contact[]>({ queryKey: ["contacts"], queryFn: getContacts })` |
| State | `name`, `submitting`, `editingId`, `editingName`, `showCreateModal`, `searchQuery`, `sortBy`, `showSort`, `deleteContactId`, `deleteContactName`, `deleteError` |
| Derived | `displayedContacts` = filter by search (case-insensitive) → sort with `localeCompare` |
| Writes | `handleCreate`, `handleUpdate`, `handleDelete` → service → `invalidateQueries(["contacts"])` |
| UI | `Sheet` (create, sort), `Dialog` (confirm delete, delete error), `FAB`, `Avatar`, `EmptyState`, `ListSkeleton` |

## 6. Backend implementation
| URL | Method | View | Serializer | Query |
|---|---|---|---|---|
| `/contacts/` | GET | `contact_list` | `ContactSerializer(many=True)` | `filter(owner=user)` |
| `/contacts/` | POST | `contact_list` | `ContactSerializer` + `save(owner=user)` | `INSERT` |
| `/contacts/:id/` | GET/PATCH/DELETE | `contact_detail` | `ContactSerializer(partial=True)` for PATCH | `get_object_or_404(Contact, id=pk, owner=user)`; DELETE checks `TransactionSplit…exists()` |

## 7. Complete connection diagram
```mermaid
sequenceDiagram
    actor U as User
    participant P as ContactsPage
    participant Q as TanStack Query
    participant S as services/contacts
    participant V as contact_list / contact_detail
    participant DB as accounts_contact
    U->>P: open Contacts tab
    P->>Q: useQuery(["contacts"])
    Q->>S: getContacts()
    S->>V: GET /contacts/
    V->>DB: SELECT … WHERE owner_id = me
    V-->>P: [{id, name, owner, created_at}, …]
    U->>P: Add "alice"
    P->>S: createContact("alice")
    S->>V: POST /contacts/ {name}
    V->>DB: INSERT (owner = me)
    V-->>P: 201 {id, name, …}
    P->>Q: invalidateQueries(["contacts"]) → refetch
    U->>P: Delete "bob"
    P->>S: deleteContact(id)
    S->>V: DELETE /contacts/id/
    V->>DB: splits exist?
    alt used in a split
        V-->>P: 400 {"error": "…part of existing transactions."}
        P->>U: "Cannot Delete Contact" dialog
    else unused
        V->>DB: DELETE
        V-->>P: 204
        P->>Q: invalidate → refetch
    end
```

## 8. Detailed code walkthrough
**Create** ([contacts/page.tsx:59-81](../../frontend/app/%28main%29/contacts/page.tsx#L59-L81)) — returns early on an empty trimmed name, sets `submitting` (the button shows a spinner), awaits the POST, then awaits the cache invalidation *before* clearing the input, so the new contact appears at the same moment the field empties. The sheet's `onSubmit` closes the sheet after `handleCreate` resolves — **even if it failed** (the error is only logged).

**Delete with a guarded dialog** — the trash button stores the id and name in state; the dialog's Delete button copies the id into a local constant, clears the state (closing the dialog), then awaits `handleDelete(id)`. On failure the backend's `error` message goes into `deleteError`, which opens the second dialog.

**Backend delete rule** — see [04_BACKEND/04_FUNCTION_BASED_VIEWS.md §5](../04_BACKEND/04_FUNCTION_BASED_VIEWS.md).

## 9. Data transformation
`"  alice  "` (input) → `"alice"` (`trim()`) → `{"name": "alice"}` → `Contact(owner=me, name="alice")` → `{"id": 4, "name": "alice", "created_at": "…Z", "owner": 1}` → row with an `Avatar` showing "A" in a colour derived from the name.

## 10. Error handling
| Case | Response | UI |
|---|---|---|
| Duplicate name | **500** (IntegrityError, F2) | Nothing (console only); the sheet closes |
| Delete contact in a split | 400 with message | Error dialog |
| Delete contact with only lend/borrow entries | 400 with message (was **500** before `646b8bd`, F3) | Error dialog with the backend message |
| Rename to empty | — (client returns early) | Nothing happens |
| List fails | — | "Failed to load contacts." + Retry |

## 11. Important design decisions
| Decision | Note |
|---|---|
| Owner set server-side | *Verified:* `read_only_fields = ["owner"]` + `save(owner=…)` |
| Search and sort client-side | *Inferred:* lists are small; no extra endpoint |
| Delete blocked rather than cascading | *Known (commit `527acd0` "protect contacts from deletion"):* deleting a contact would orphan or destroy money history |
| Renaming does not touch other caches | Transactions and balances show the old name until refetched |

## 12. Interview questions
- **Beginner:** How does the backend make sure a new contact belongs to the logged-in user?
- **Intermediate:** Why does creating a duplicate contact name cause a 500 instead of a 400, and how would you fix it?
- **Advanced:** Should deleting a contact be blocked, cascade, or "archive" the contact? Discuss data integrity, user expectations and the balance calculations.

## 13. Practical exercise
F3 was fixed in `646b8bd`; read `test_delete_contact_with_individual_transaction_returns_400` in `DataIntegrityRegressionTests` to see how it is pinned. Now fix F2 the same way: add `validate_name` to `ContactSerializer` (pass `context={"request": request}` from both views) so a duplicate name returns 400, and write a test asserting it.

## 14. Related chapters
[04_BACKEND/06_SERIALIZERS.md §5](../04_BACKEND/06_SERIALIZERS.md) · [07_DATABASE/04_KEYS_CONSTRAINTS_AND_ON_DELETE.md](../07_DATABASE/04_KEYS_CONSTRAINTS_AND_ON_DELETE.md) · [05_AUTHENTICATION_AND_SECURITY/08_USER_OWNERSHIP_AND_DATA_ISOLATION.md](../05_AUTHENTICATION_AND_SECURITY/08_USER_OWNERSHIP_AND_DATA_ISOLATION.md)
