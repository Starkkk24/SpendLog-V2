# Appendix 05 — Reusable Code Patterns from SpendLog

> Patterns copied from the codebase (file references given) that you can reuse when extending SpendLog. Where a snippet is a generalisation rather than a copy, it is marked *Illustrative*.

---

## Backend

### 1. A protected, owner-scoped detail endpoint
```python
# pattern from views.py — contact_detail
@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def contact_detail(request, pk):
    contact = get_object_or_404(Contact, id=pk, owner=request.user)
    ...
```

### 2. Server-assigned ownership on create
```python
# views.py — contact_list POST + serializers.py — ContactSerializer
class ContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contact
        fields = "__all__"
        read_only_fields = ["owner"]

serializer = ContactSerializer(data=request.data)
if serializer.is_valid():
    serializer.save(owner=request.user)
```

### 3. Passing the request (and other objects) into a serializer
```python
# views.py — individual_transaction_list
serializer = IndividualTransactionSerializer(
    data=request.data,
    context={"request": request, "contact": contact},
)
# inside the serializer
user = self.context["request"].user
contact = self.context.get("contact")
```

### 4. Atomic parent + children insert
```python
# serializers.py — TransactionSerializer.create (condensed)
with transaction.atomic():
    transaction_obj = Transaction.objects.create(**validated_data)
    TransactionSplit.objects.bulk_create([
        TransactionSplit(transaction=transaction_obj, **split_data) for split_data in splits_data
    ])
```

### 5. One queryset that both scopes and pre-loads
```python
# views.py — get_user_transactions
Transaction.objects.filter(Q(payer_user=user) | Q(payer_contact__owner=user)) \
    .select_related("payer_user", "payer_contact") \
    .prefetch_related("splits__user", "splits__contact")
```

### 6. Re-fetch after write for a consistent response
```python
# views.py — transaction_list POST
transaction_obj = serializer.save()
transaction_obj = get_user_transactions(request.user).get(id=transaction_obj.id)
return Response(TransactionSerializer(transaction_obj).data, status=201)
```

### 7. Bulk conditional update in the database
```python
# views.py — settle_contact_view
IndividualTransaction.objects.filter(contact=contact, settled_amount__lt=F("amount")) \
    .update(settled_amount=F("amount"))
```

### 8. Strict datetime query parameters
```python
# views.py — statement_view
parsed = parse_datetime(value)
if parsed is None or timezone.is_naive(parsed):
    return Response({"error": f"'{param}' must be an ISO datetime with a timezone."}, status=400)
```

### 9. A query-count regression test
```python
# tests.py — pattern
with CaptureQueriesContext(connection) as ctx:
    response = self.client.get(path)
self.assertEqual(response.status_code, 200)
self.assertLessEqual(len(ctx.captured_queries), 4)
```

### 10. A "foreign object looks like a missing object" test
```python
# tests.py — test_other_users_contact_returns_404_without_data (condensed)
unknown = self.client.get("/contacts/999999/balance/")
response = self.client.get(f"/contacts/{stranger_contact.id}/balance/")
self.assertEqual(response.status_code, 404)
self.assertEqual(response.data, unknown.data)
self.assertNotIn("secret", str(response.content))
```

## Frontend

### 11. A service function
```ts
// services/contacts.ts
export async function updateContact(id: number, name: string) {
    const response = await api.patch(`/contacts/${id}/`, { name });
    return response.data;
}
```

### 12. A read with a key that includes every input
```tsx
// contacts/[id]/page.tsx (condensed)
const { data, isPending, isError, refetch } = useQuery<BalanceData>({
    queryKey: ["contactBalance", contactId, showSettled],
    queryFn: () => getBalance(contactId, showSettled),
    enabled: Number.isFinite(contactId) && contactId > 0,
});
```

### 13. Write, then invalidate by prefix
```tsx
// transactions/[id]/page.tsx — invalidateFinancialData
await Promise.all([
    queryClient.invalidateQueries({ queryKey: ["transactions"] }),
    queryClient.invalidateQueries({ queryKey: ["profileBalance"] }),
    queryClient.invalidateQueries({ queryKey: ["contactBalance"] }),
]);
```

### 14. Exact money splitting in integer minor units
```ts
// CreateTransactionModal.tsx — splitIntoEqualAmounts
const totalCents = Math.round(total * 100);
const baseCents = Math.floor(totalCents / count);
const remainderCents = totalCents - baseCents * count;
return Array.from({ length: count }, (_, i) => ((baseCents + (i < remainderCents ? 1 : 0)) / 100).toFixed(2));
```

### 15. Local date-time to an absolute timestamp
```ts
// lib/datetime.ts
export function toApiDateTime(local: string) {
    const date = new Date(local);
    return Number.isNaN(date.getTime()) ? local : date.toISOString();
}
```

### 16. Flattening any DRF error into one message
```ts
// EditTransactionModel.tsx — apiError (see 06_FRONTEND/08_ERROR_HANDLING.md)
setSaveError(axios.isAxiosError(e) ? apiError(e.response?.data) ?? "Unable to save." : "Unable to save.");
```

### 17. A tiny external store for global UI (toasts)
```tsx
// components/ui/Toast.tsx (condensed)
let items: ToastItem[] = [];
const listeners = new Set<() => void>();
const emit = () => listeners.forEach((l) => l());
export function Toaster() {
    const toasts = useSyncExternalStore(subscribe, () => items, () => []);
    ...
}
```

### 18. Keep an overlay mounted during its exit animation
```ts
// hooks/useOverlay.ts — usePresence
const [mounted, setMounted] = useState(open);
if (open && !mounted) setMounted(true);
const closing = mounted && !open;
useEffect(() => {
    if (!closing) return;
    const timer = setTimeout(() => setMounted(false), exitMs);
    return () => clearTimeout(timer);
}, [closing, exitMs]);
```
