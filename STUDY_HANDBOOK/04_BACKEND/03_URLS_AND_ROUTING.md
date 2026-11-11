# 03 — URLs and Routing

> **Module:** 04 Backend · **Source file:** [backend/backend/urls.py](../../backend/backend/urls.py) (44 lines)

---

## 1. Concept: what routing means

*Routing* is choosing which code handles a request, based on its path. Django keeps an ordered list of patterns, `urlpatterns`. For each request it walks the list top to bottom and calls the view of the **first** pattern that matches. If none match, it returns 404.

## 2. SpendLog's URL file, line by line

```python
from django.contrib import admin
from django.urls import path
from accounts.views import LoginAPI, SignupAPI, protected_view, LogoutAPI, contact_list, contact_detail, \
    transaction_list, transaction_detail, balance_view, statement_view, profile_balance_view, settle_contact_view, \
    settle_split_view, unsettle_split_view, individual_transaction_list, delete_individual_transaction_view, \
    settle_individual_transaction_view, unsettle_individual_transaction_view
from rest_framework_simplejwt.views import TokenRefreshView
# from rest_framework_simplejwt.views import TokenObtainPairView

urlpatterns = [
    path('admin/', admin.site.urls),
    # path('login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('login/', LoginAPI.as_view()),
    path('signup/', SignupAPI.as_view()),
    path('protected/', protected_view),
    path('refresh/', TokenRefreshView.as_view()),
    path('logout/', LogoutAPI.as_view()),
    path('contacts/', contact_list),
    path('contacts/<int:pk>/', contact_detail),
    path("transactions/", transaction_list),
    path("transactions/<int:pk>/", transaction_detail),
    path('contacts/<int:pk>/balance/', balance_view),
    path('contacts/<int:pk>/settle-all/', settle_contact_view),
    path('contacts/<int:pk>/statement/', statement_view),
    path('profile/balance/', profile_balance_view),
    path("transaction-splits/<int:split_id>/settle/", settle_split_view),
    path("transaction-splits/<int:split_id>/unsettle/", unsettle_split_view),
    path("contacts/<int:contact_id>/individual-transactions/", individual_transaction_list,),
    path("individual-transactions/<int:transaction_id>/settle/", settle_individual_transaction_view,),
    path("individual-transactions/<int:transaction_id>/unsettle/", unsettle_individual_transaction_view,),
    path("individual-transactions/<int:transaction_id>/", delete_individual_transaction_view,),
]
```

(The import line is wrapped here for readability; in the file it is one long line.)

### `path(route, view)`

| Argument | Meaning |
|---|---|
| `route` | A string pattern. No leading slash. Literal text must match exactly. |
| `view` | A callable that takes `request` (and captured values) and returns a response. |
| `name=` (optional) | A name for reverse lookups (`reverse("token_obtain_pair")`). SpendLog does not name its routes. |

### Path converters: `<int:pk>`

`<int:pk>` matches one or more digits, converts them to a Python `int`, and passes them to the view as a **keyword argument** named `pk`:

```text
GET /contacts/4/balance/   →   balance_view(request, pk=4)
GET /contacts/abc/balance/ →   no match → 404 (the view never runs)
```

The name inside the brackets must match the view's parameter name. That is why the views use different names:

| Pattern | View signature |
|---|---|
| `contacts/<int:pk>/` | `def contact_detail(request, pk)` |
| `transaction-splits/<int:split_id>/settle/` | `def settle_split_view(request, split_id)` |
| `contacts/<int:contact_id>/individual-transactions/` | `def individual_transaction_list(request, contact_id)` |
| `individual-transactions/<int:transaction_id>/` | `def delete_individual_transaction_view(request, transaction_id)` |

### Class views: `.as_view()`

URL patterns need a *function*. A class like `LoginAPI` is not one, so `LoginAPI.as_view()` builds a function that, per request, creates a `LoginAPI` instance and calls its `dispatch()` method. Function views decorated with `@api_view` are already callables, so they are passed directly. See [05_CLASS_BASED_VIEWS_AND_APIVIEW.md](05_CLASS_BASED_VIEWS_AND_APIVIEW.md).

### `admin.site.urls`

A ready-made list of URL patterns for the admin. Everything under `/admin/` is delegated to it.

## 3. How a URL is matched — worked example

Request: `POST /individual-transactions/9/settle/`

| Pattern tried | Match? |
|---|---|
| `admin/` … `profile/balance/` | No (different text) |
| `transaction-splits/<int:split_id>/settle/` | No — starts with `transaction-splits` |
| `contacts/<int:contact_id>/individual-transactions/` | No |
| `individual-transactions/<int:transaction_id>/settle/` | **Yes** → `settle_individual_transaction_view(request, transaction_id=9)` |

Order matters only when two patterns could match the same path. Here every pattern is distinct, so order does not affect behaviour. `individual-transactions/<int:transaction_id>/` (the DELETE route) is listed after the `/settle/` and `/unsettle/` routes, but even if it were first it would not match `/9/settle/`, because `path()` patterns must match the whole path.

## 4. One URL, several methods

The URL decides *which view*; the HTTP method is handled *inside* the view:

```text
/contacts/4/   GET    → contact_detail, request.method == "GET"    → read
               PATCH  → contact_detail, request.method == "PATCH"  → rename
               DELETE → contact_detail, request.method == "DELETE" → delete
               PUT    → contact_detail is not called; @api_view returns 405
```

## 5. What SpendLog does not use

| Feature | What it would look like | Note |
|---|---|---|
| `include()` | `path("api/", include("accounts.urls"))` | Lets each app own its URLs; SpendLog has a single flat table (the README's mention of `accounts/urls.py` is outdated) |
| Namespaces | `app_name = "accounts"` | Only needed with `include()` and `reverse()` |
| DRF routers | `router.register("contacts", ContactViewSet)` | Only with ViewSets |
| `re_path()` | Regex patterns | `path()` converters are enough |
| An `/api/` prefix | `api/contacts/` | All API paths are at the root, beside `/admin/` |

## 6. Trailing slashes

Every route ends with `/`. With Django's default `APPEND_SLASH = True`, a `GET /contacts` is redirected to `/contacts/`. A `POST /contacts` cannot be redirected safely (the body would be lost), so in `DEBUG` mode Django raises a `RuntimeError` explaining the problem. Every frontend service includes the trailing slash.

## 7. Adding a new endpoint — the checklist

1. Write the view in `accounts/views.py` with `@api_view([...])` and `@permission_classes([IsAuthenticated])`.
2. Scope every query to `request.user`.
3. Import the view in `backend/urls.py` and add a `path(...)` with a converter whose name matches the view's parameter.
4. Add a service function in `frontend/services/`.
5. Add a test in `accounts/tests.py`, including a "another user's id returns 404" case.
6. Update [PROJECT_INVENTORY.md §4](../00_START_HERE/PROJECT_INVENTORY.md) and [14_APPENDICES/01_API_ENDPOINT_REFERENCE.md](../14_APPENDICES/01_API_ENDPOINT_REFERENCE.md).

## Related chapters
- [14_APPENDICES/01_API_ENDPOINT_REFERENCE.md](../14_APPENDICES/01_API_ENDPOINT_REFERENCE.md)
- [04_FUNCTION_BASED_VIEWS.md](04_FUNCTION_BASED_VIEWS.md)
