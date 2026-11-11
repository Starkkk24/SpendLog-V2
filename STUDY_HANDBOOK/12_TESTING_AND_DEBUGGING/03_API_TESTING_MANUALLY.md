# 03 — Testing the API Manually (curl, HTTPie, Postman)

> **Module:** 12 Testing & Debugging · There is **no Postman collection** in the repository. The recipes below work against a local backend (`http://127.0.0.1:8000`) started with `USE_SUPABASE=False python manage.py runserver`.

---

## 1. Log in and keep the token

```bash
API=http://127.0.0.1:8000

curl -s -X POST $API/signup/ -H "Content-Type: application/json" \
     -d '{"username":"demo","password":"demo12345","password2":"demo12345"}'
# {"message":"User created successfully"}

TOKENS=$(curl -s -X POST $API/login/ -H "Content-Type: application/json" \
     -d '{"username":"demo","password":"demo12345"}')
ACCESS=$(echo "$TOKENS"  | python3 -c "import sys,json; print(json.load(sys.stdin)['access'])")
REFRESH=$(echo "$TOKENS" | python3 -c "import sys,json; print(json.load(sys.stdin)['refresh'])")
```

## 2. Call protected endpoints

```bash
curl -s $API/protected/ -H "Authorization: Bearer $ACCESS"
# {"message":"You are logged in","id":1,"user":"demo"}

curl -s -X POST $API/contacts/ -H "Authorization: Bearer $ACCESS" -H "Content-Type: application/json" \
     -d '{"name":"alice"}'
# {"id":1,"name":"alice","created_at":"…","owner":1}

curl -s $API/contacts/ -H "Authorization: Bearer $ACCESS"
```

## 3. Create a transaction

```bash
curl -s -X POST $API/transactions/ -H "Authorization: Bearer $ACCESS" -H "Content-Type: application/json" -d '{
  "payer_user": 1, "payer_contact": null, "total_amount": "300.00", "note": "Dinner",
  "transaction_datetime": "2026-11-01T14:00:00Z",
  "splits": [
    {"user": 1, "contact": null, "amount": "150.00"},
    {"user": null, "contact": 1, "amount": "150.00"}
  ]}'
```

Try breaking a rule to see the validation messages: change one split to `"100.00"` (sum mismatch), or remove your own split while you are the payer ("The payer must appear exactly once in the splits.").

## 4. Balances, settlement, statements

```bash
curl -s "$API/contacts/1/balance/?settled=false" -H "Authorization: Bearer $ACCESS"
curl -s -X POST $API/transaction-splits/2/settle/ -H "Authorization: Bearer $ACCESS" \
     -H "Content-Type: application/json" -d '{"amount": 50}'
curl -s "$API/contacts/1/statement/?status=all&from=2026-10-01T00:00:00Z" -H "Authorization: Bearer $ACCESS"
curl -s $API/profile/balance/ -H "Authorization: Bearer $ACCESS"
```

## 5. Refresh and logout

```bash
curl -s -X POST $API/refresh/ -H "Content-Type: application/json" -d "{\"refresh\":\"$REFRESH\"}"
# {"access":"eyJ…"}

curl -s -X POST $API/logout/ -H "Content-Type: application/json" -d "{\"refresh\":\"$REFRESH\"}"
# {"message":"Logged out"}

curl -s -X POST $API/refresh/ -H "Content-Type: application/json" -d "{\"refresh\":\"$REFRESH\"}"
# 401 {"detail":"Token is blacklisted","code":"token_not_valid"}   (message text may vary)
```

## 6. Try the security rules yourself

1. Create a second user, log in as them, and request the first user's contact: `curl $API/contacts/1/ -H "Authorization: Bearer $ACCESS2"` → 404.
2. Send no token: `curl $API/contacts/` → 401.
3. Send `PUT`: `curl -X PUT $API/contacts/1/ -H "Authorization: Bearer $ACCESS"` → 405.

## 7. HTTPie and Postman equivalents

| Tool | Login | Authenticated GET |
|---|---|---|
| HTTPie | `http POST :8000/login/ username=demo password=demo12345` | `http :8000/contacts/ "Authorization:Bearer $ACCESS"` |
| Postman | POST `{{api}}/login/`, Body → raw JSON; Tests tab: `pm.environment.set("access", pm.response.json().access)` | Authorization tab → Bearer Token → `{{access}}` |

## 8. Against production

The same commands work with `API=https://<your-render-service>.onrender.com` and a real account. Be aware you are changing real data. CORS does not apply to curl or Postman.

## Related chapters
- [14_APPENDICES/01_API_ENDPOINT_REFERENCE.md](../14_APPENDICES/01_API_ENDPOINT_REFERENCE.md)
- [05_DEBUGGING_REQUEST_FLOWS.md](05_DEBUGGING_REQUEST_FLOWS.md)
