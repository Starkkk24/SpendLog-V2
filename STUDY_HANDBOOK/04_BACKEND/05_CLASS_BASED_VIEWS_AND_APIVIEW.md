# 05 — Class-Based Views and `APIView`

> **Module:** 04 Backend · **Source file:** [backend/accounts/views.py:28-85](../../backend/accounts/views.py#L28-L85) · **Prerequisites:** [03_FOUNDATION_CONCEPTS/01_PYTHON_CONCEPTS_USED.md §2–4](../03_FOUNDATION_CONCEPTS/01_PYTHON_CONCEPTS_USED.md)

SpendLog has three class-based views of its own — `LoginAPI`, `SignupAPI`, `LogoutAPI` — plus SimpleJWT's `TokenRefreshView`. They are small, which makes them ideal for learning how classes, inheritance and `self` work in DRF.

---

## 1. Reading `class LoginAPI(APIView):`

```python
# backend/accounts/views.py:28-43
class LoginAPI(APIView):
    def post(self, request):
        username = request.data.get("username")
        password = request.data.get("password")

        user = authenticate(username=username, password=password)

        if user is not None:
            refresh = RefreshToken.for_user(user)

            return Response({
                "access": str(refresh.access_token),
                "refresh": str(refresh)
            })

        return Response({"error": "Invalid credentials"}, status=401)
```

| Piece | Meaning |
|---|---|
| `class LoginAPI` | Defines a new class named `LoginAPI` |
| `(APIView)` | **Inherits** from DRF's `APIView`: `LoginAPI` gets all of `APIView`'s methods (`dispatch`, `initial`, `handle_exception`, …) and settings (`authentication_classes`, `permission_classes`, …) |
| `def post(self, request):` | A method. DRF calls it for HTTP **POST** requests |
| `self` | The `LoginAPI` instance DRF created for *this* request (one instance per request) |
| `request` | DRF's `Request`; `request.data` is the parsed JSON body |
| `return Response(...)` | The method's return value becomes the HTTP response |

## 2. How DRF turns a POST into a call to `post()`

```mermaid
sequenceDiagram
    participant URL as path('login/', LoginAPI.as_view())
    participant V as view function made by as_view()
    participant I as LoginAPI instance (self)
    participant D as APIView.dispatch
    URL->>V: request
    V->>I: LoginAPI()  (new instance per request)
    V->>D: self.dispatch(request)
    D->>D: request = Request(django_request)
    D->>D: initial(): authenticate, check permissions, throttle
    D->>D: handler = getattr(self, request.method.lower())  → self.post
    D->>I: self.post(request)
    I-->>D: Response
    D-->>V: finalized Response
```

The key line inside `dispatch` is, in essence:

> *Illustrative, simplified from DRF.*
> ```python
> handler = getattr(self, request.method.lower(), self.http_method_not_allowed)
> response = handler(request, *args, **kwargs)
> ```

So the HTTP verb is mapped to a method *by name*:

| HTTP method | Method DRF looks for | Defined in SpendLog? |
|---|---|---|
| GET | `get(self, request)` | No — `GET /login/` returns **405** |
| POST | `post(self, request)` | **Yes**, in all three classes |
| PUT | `put(self, request)` | No |
| PATCH | `patch(self, request)` | No |
| DELETE | `delete(self, request)` | No |
| OPTIONS | `options(self, request)` | Inherited from `APIView` (describes the view) |

> *Illustrative example — not SpendLog code.* If you wanted `/contacts/` as a class:
> ```python
> class ContactListAPI(APIView):
>     permission_classes = [IsAuthenticated]          # class attribute replaces the decorator
>
>     def get(self, request):
>         contacts = Contact.objects.filter(owner=request.user)
>         return Response(ContactSerializer(contacts, many=True).data)
>
>     def post(self, request):
>         serializer = ContactSerializer(data=request.data)
>         serializer.is_valid(raise_exception=True)    # raises → DRF returns 400 automatically
>         serializer.save(owner=request.user)
>         return Response(serializer.data, status=201)
> ```
> Same behaviour as SpendLog's `contact_list` function; methods replace the `if request.method == …` branches.

## 3. Authentication and permissions on class views

Class views read them from class attributes; if a class does not set them, the global defaults apply:

| View | `authentication_classes` | `permission_classes` | Effective behaviour |
|---|---|---|---|
| `LoginAPI` | global → `JWTAuthentication` | global → `AllowAny` | Anyone may call it |
| `SignupAPI` | same | same | Anyone may call it |
| `LogoutAPI` | same | same | Anyone may call it; the refresh token in the body is what matters |

> **Watch out (F7):** "Anyone may call it" has one surprise. `JWTAuthentication` still *runs* on these views. If the request carries an **invalid** `Authorization` header — e.g. the browser still has an expired access token in `localStorage` — authentication fails with **401 before `post()` runs**, even though the view allows anonymous users. Verified (run): `POST /login/` with `Authorization: Bearer not-a-real-token` → 401; without the header → 200. In SpendLog the Axios interceptor usually hides this (it refreshes and retries). A robust fix is `authentication_classes = []` on `LoginAPI` and `SignupAPI`.

## 4. `LoginAPI` step by step

| Step | Code | What happens |
|---|---|---|
| 1 | `request.data.get("username")` | Read from the JSON body. `.get()` returns `None` if missing (no `KeyError`). The frontend already trims whitespace. |
| 2 | `authenticate(username=..., password=...)` | Django's auth backend loads the user by username and checks the password against its stored hash. Returns the `User` or `None`. Inactive users (`is_active=False`) also get `None`. |
| 3 | `RefreshToken.for_user(user)` | SimpleJWT builds a refresh token with claims `token_type="refresh"`, `exp` (now + 7 days), `iat`, `jti` (unique id) and `user_id`. Because `token_blacklist` is installed, it also records an `OutstandingToken` row. |
| 4 | `refresh.access_token` | Derives an access token (`token_type="access"`, `exp` now + 10 minutes, same `user_id`). |
| 5 | `str(...)` | Encodes each token as the `header.payload.signature` string. |
| 6 | `Response({...})` | 200 with `{"access": "...", "refresh": "..."}` |
| 7 | Failure | `401 {"error": "Invalid credentials"}` — the same message whether the username or the password was wrong, so attackers cannot discover which usernames exist |

Not done: updating `last_login` (`authenticate()` does not, and SimpleJWT's `UPDATE_LAST_LOGIN` is `False`), rate limiting, lockout after failed attempts.

## 5. `SignupAPI`

```python
# views.py:45-59
class SignupAPI(APIView):
    def post(self, request):
        serializer = SignupSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({"message":"User created successfully"}, status=201)
        return Response(serializer.errors, status=400)
```

The view is a thin shell: all rules (username unique, passwords match) live in `SignupSerializer` — see [06_SERIALIZERS.md §4](06_SERIALIZERS.md). The user is **not** logged in automatically; the frontend sends them to `/login`.

## 6. `LogoutAPI`

```python
# views.py:76-85
class LogoutAPI(APIView):
    def post(self, request):
        refresh_token = request.data.get("refresh")
        try:
            token = RefreshToken(refresh_token)   # parse + verify signature and expiry
            token.blacklist()                      # insert a BlacklistedToken row
            return Response({"message": "Logged out"})
        except:
            return Response({"error": "Invalid token"}, status=400)
```

| Step | Meaning |
|---|---|
| `RefreshToken(refresh_token)` | Decodes and verifies the token. Raises `TokenError` if it is malformed, expired, or already blacklisted. |
| `token.blacklist()` | Records the token's `jti` in `token_blacklist_blacklistedtoken`. From now on `/refresh/` rejects it with 401 (Verified (run)). |
| bare `except:` | Catches everything, including unrelated bugs. `except TokenError:` would be more precise. |
| What logout does **not** do | It cannot revoke the **access** token. That token stays valid until it expires — up to 10 minutes. Verified (run): after logout, the old access token still gets 200 from `/protected/`. The frontend deletes it from `localStorage`, which is why this is acceptable for most threats. |

## 7. `TokenRefreshView` (SimpleJWT)

`path('refresh/', TokenRefreshView.as_view())` mounts a ready-made class view. It accepts `POST {"refresh": "<token>"}`, verifies it (signature, expiry, **not blacklisted**), and returns `{"access": "<new token>"}`. Because `ROTATE_REFRESH_TOKENS` is `False`, no new refresh token is returned. On failure it returns 401 `token_not_valid`.

## 8. Generic views and ViewSets — not used, but worth knowing

| DRF class | What it automates | Would replace in SpendLog |
|---|---|---|
| `GenericAPIView` | `get_queryset()`, `get_object()`, `get_serializer()` | The `get_object_or_404(...)` calls |
| `ListCreateAPIView` | GET list + POST create | `contact_list` |
| `RetrieveUpdateDestroyAPIView` | GET/PATCH/PUT/DELETE one object | `contact_detail` (with an override for the delete rule) |
| `ModelViewSet` + `DefaultRouter` | All of the above plus URL generation | `contact_list` + `contact_detail` + their two `path()` lines |

> *Illustrative example — not SpendLog code.*
> ```python
> class ContactViewSet(viewsets.ModelViewSet):
>     serializer_class = ContactSerializer
>     permission_classes = [IsAuthenticated]
>
>     def get_queryset(self):                      # ownership in one place
>         return Contact.objects.filter(owner=self.request.user)
>
>     def perform_create(self, serializer):
>         serializer.save(owner=self.request.user)
>
> router = DefaultRouter()
> router.register("contacts", ContactViewSet, basename="contact")
> urlpatterns += router.urls                       # /contacts/ and /contacts/<pk>/
> ```

Why SpendLog does not use them *(inferred)*: most endpoints are not plain CRUD (balances, settlements, statements), and the explicit functions are easier to read while learning. For contacts, a ViewSet would be a reasonable refactor.

## Check yourself
1. What exactly does `(APIView)` give `LoginAPI`?
2. Which method does DRF call for `PATCH /logout/`, and what is the response?
3. Why can a stale access token make `/login/` fail, and how does the frontend recover?
4. After logout, which token is still usable, and for how long?

## Related chapters
- [05_AUTHENTICATION_AND_SECURITY/04_LOGIN_AND_SIGNUP_IMPLEMENTATION.md](../05_AUTHENTICATION_AND_SECURITY/04_LOGIN_AND_SIGNUP_IMPLEMENTATION.md)
- [05_AUTHENTICATION_AND_SECURITY/05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md](../05_AUTHENTICATION_AND_SECURITY/05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md)
