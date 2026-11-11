# 03 — Django REST Framework Fundamentals

> **Module:** 03 Foundation Concepts · **Read time:** 30 minutes · **Prerequisites:** [02_DJANGO_FUNDAMENTALS.md](02_DJANGO_FUNDAMENTALS.md)

Django by itself is built around HTML pages and forms. Django REST Framework (DRF) adds what an API needs: JSON in and out, pluggable authentication and permissions, serializers for validation, and proper HTTP status codes.

---

## 1. Plain Django view vs DRF view

> *Illustrative example — not SpendLog code.*
> ```python
> # Plain Django
> from django.http import JsonResponse
> def contacts(request):
>     data = [{"id": c.id, "name": c.name} for c in Contact.objects.all()]
>     return JsonResponse(data, safe=False)
> ```

SpendLog's DRF version ([views.py:88-100](../../backend/accounts/views.py#L88-L100)):

```python
@api_view(["GET", "POST"])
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

What DRF added:

| Feature | Line | Without DRF you would have to… |
|---|---|---|
| Method restriction | `@api_view(["GET", "POST"])` | Check `request.method` and return 405 yourself |
| Authentication | (global `JWTAuthentication`) | Parse the header, verify the token, load the user |
| Permission | `@permission_classes([IsAuthenticated])` | Return 401 yourself for anonymous requests |
| Parsed body | `request.data` | `json.loads(request.body)` and handle errors |
| Serialization | `ContactSerializer(contacts, many=True).data` | Hand-build dictionaries |
| Validation | `serializer.is_valid()`, `serializer.errors` | Write checks and error formats by hand |
| Content negotiation | `Response(...)` | Choose JSON vs browsable HTML yourself |

## 2. The five DRF building blocks SpendLog uses

```mermaid
flowchart LR
    R["Request<br/>request.data<br/>request.query_params<br/>request.user"] --> V["View<br/>APIView / @api_view"]
    V --> AU["Authentication<br/>JWTAuthentication"]
    V --> PE["Permissions<br/>IsAuthenticated"]
    V --> SE["Serializer<br/>ModelSerializer"]
    V --> RS["Response<br/>Response(data, status)"]
```

### 2.1 `Request`
DRF wraps Django's request:

| Attribute | Contains | SpendLog example |
|---|---|---|
| `request.data` | Parsed JSON body (POST/PATCH) | `request.data.get("username")` in `LoginAPI` |
| `request.query_params` | URL `?key=value` pairs | `request.query_params.get("settled", "false")` in `balance_view` |
| `request.user` | The authenticated `User` or `AnonymousUser` | Every protected view |
| `request.method` | `"GET"`, `"POST"`, … | Branching in `contact_list` |

### 2.2 Views
Two styles, both used:
- **Class:** `class LoginAPI(APIView): def post(self, request): ...` — DRF calls the method named after the HTTP verb. See [04_BACKEND/05_CLASS_BASED_VIEWS_AND_APIVIEW.md](../04_BACKEND/05_CLASS_BASED_VIEWS_AND_APIVIEW.md).
- **Function:** `@api_view([...]) def contact_list(request): ...` — DRF builds a class around your function. See [04_BACKEND/04_FUNCTION_BASED_VIEWS.md](../04_BACKEND/04_FUNCTION_BASED_VIEWS.md).

### 2.3 Authentication classes
Answer "**who** is this?". Configured once in settings:

```python
# backend/backend/settings.py
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    )
}
```

### 2.4 Permission classes
Answer "**may** they do this?". SpendLog sets them per view: `@permission_classes([IsAuthenticated])`. With no global `DEFAULT_PERMISSION_CLASSES`, DRF's default is `AllowAny` — which is why `LoginAPI` and `SignupAPI` (no decorator) are open, as they must be.

### 2.5 Serializers
Convert and validate. Covered from zero in [04_BACKEND/06_SERIALIZERS.md](../04_BACKEND/06_SERIALIZERS.md); the lifecycle in one line:

```text
Serializer(data=request.data) → .is_valid() → field checks → validate() → .validated_data → .save() → create()/update() → .data
```

### 2.6 `Response`
`Response(data, status=201)` — `data` can be dicts, lists, `Decimal`s, datetimes; DRF renders JSON. Without `status`, it is 200.

## 3. Why the browser shows a nice page for `/contacts/`

Open a DRF endpoint in a browser and you get the *browsable API* — an HTML page with the JSON and forms. DRF chooses HTML because the browser's `Accept` header asks for it; Axios asks for JSON. This works in SpendLog only if you are authenticated, which a plain browser tab is not (JWT is a header, not a cookie), so you will mostly see "Authentication credentials were not provided."

## 4. SimpleJWT in one paragraph

SimpleJWT is a DRF add-on that creates and verifies JSON Web Tokens. SpendLog uses three things from it: `RefreshToken.for_user(user)` to mint a token pair at login, `JWTAuthentication` to read the `Authorization` header on each request, and `TokenRefreshView` at `/refresh/`. Its optional `token_blacklist` app stores refresh tokens so `LogoutAPI` can blacklist them. Details: [05_AUTHENTICATION_AND_SECURITY/03_JWT_FUNDAMENTALS.md](../05_AUTHENTICATION_AND_SECURITY/03_JWT_FUNDAMENTALS.md).

## Check yourself
1. What is the difference between `request.data` and `request.query_params`?
2. Why are `/login/` and `/signup/` reachable without a token?
3. Which settings key decides how users are identified?
4. In which order do authentication and permission checks happen, and what status code does each produce on failure?

## Related chapters
- [04_HTTP_AND_REST_API_FUNDAMENTALS.md](04_HTTP_AND_REST_API_FUNDAMENTALS.md)
- [04_BACKEND/09_REQUEST_RESPONSE_HANDLING.md](../04_BACKEND/09_REQUEST_RESPONSE_HANDLING.md)
