# Appendix 04 — Imports and Decorators Reference

> Every import in the backend's main files and the frontend's key modules, with what it is for. Concept explanations: [03_FOUNDATION_CONCEPTS/01_PYTHON_CONCEPTS_USED.md](../03_FOUNDATION_CONCEPTS/01_PYTHON_CONCEPTS_USED.md).

---

## Backend imports

| Import | From | Used for | File |
|---|---|---|---|
| `models` | `django.db` | `models.Model`, field classes, `UniqueConstraint`, `PROTECT`, `CASCADE` | models.py |
| `User` | `django.contrib.auth.models` | The built-in user model | models.py, serializers.py, views.py, tests.py |
| `serializers` | `rest_framework` | `ModelSerializer`, fields, `ValidationError` | serializers.py |
| `transaction` | `django.db` | `transaction.atomic()` in serializers | serializers.py |
| `transaction as db_transaction` | `django.db` | `atomic()` in views (renamed to avoid clashing with `transaction` variables) | views.py |
| `Q`, `F` | `django.db.models` | OR conditions; column references in updates/filters | views.py |
| `Q`, `Sum` | `django.db.models` | Imported in serializers; **`Q` and `Sum` are unused there** | serializers.py |
| `Decimal` | `decimal` | Exact parsing of settle amounts | views.py, tests.py |
| `api_view`, `permission_classes` | `rest_framework.decorators` | Function-view decorators | views.py |
| `IsAuthenticated` | `rest_framework.permissions` | Require login | views.py |
| `Response` | `rest_framework.response` | DRF response (imported three times) | views.py |
| `APIView` | `rest_framework.views` | Base class of the auth views (imported twice) | views.py |
| `authenticate` | `django.contrib.auth` | Password check at login | views.py |
| `RefreshToken` | `rest_framework_simplejwt.tokens` | Mint tokens; blacklist at logout (imported twice) | views.py |
| `get_object_or_404` | `django.shortcuts` | Lookup or 404 | views.py |
| `render` | `django.shortcuts` | **Unused** (left from `startapp`) | views.py |
| `timezone` | `django.utils` | `is_naive()` check for statement bounds; `now()` in tests | views.py, tests.py |
| `parse_datetime` | `django.utils.dateparse` | Parse `from`/`to` query parameters | views.py |
| `admin` | `django.contrib` | `@admin.register`, `admin.site.urls` | admin.py, urls.py |
| `path` | `django.urls` | URL patterns | urls.py |
| `TokenRefreshView` | `rest_framework_simplejwt.views` | `/refresh/` | urls.py |
| `Path` | `pathlib` | `BASE_DIR` | settings.py |
| `load_dotenv` | `dotenv` | Load `.env` | settings.py |
| `os` | stdlib | `os.environ` | settings.py, manage.py, wsgi.py |
| `timedelta` | `datetime` | Token lifetimes; test dates | settings.py, tests.py |
| `connection` | `django.db` | `CaptureQueriesContext(connection)` | tests.py |
| `CaptureQueriesContext` | `django.test.utils` | Record SQL in a block | tests.py |
| `APIRequestFactory`, `APITestCase` | `rest_framework.test` | Fake requests; test base class | tests.py |
| `AppConfig` | `django.apps` | App configuration | apps.py |
| `get_wsgi_application` / `get_asgi_application` | `django.core.wsgi` / `django.core.asgi` | Server entry points | wsgi.py / asgi.py |

## Backend decorators

| Decorator | Applied to | Effect | Order rule |
|---|---|---|---|
| `@api_view([...methods])` | function views | Builds a DRF `APIView` around the function; 405 for other methods | Must be the **top** decorator |
| `@permission_classes([IsAuthenticated])` | function views | Sets the permission list read by `api_view` | Must be **below** `@api_view` |
| `@admin.register(Model)` | `ModelAdmin` subclasses | Registers the admin screen | — |
| `@property` | — | Not used (suggested for `remaining_amount`) | — |

## Frontend imports (key ones)

| Import | From | Used for |
|---|---|---|
| `axios` | `axios` | `axios.create`, plain `axios.post` for refresh, `axios.isAxiosError` |
| `api` | `@/lib/api` | The configured instance (all services) |
| `useQuery`, `useQueryClient`, `useIsFetching`, `keepPreviousData`, `QueryClient`, `QueryClientProvider` | `@tanstack/react-query` | Server-state cache |
| `ReactQueryDevtools` | `@tanstack/react-query-devtools` | Dev inspector |
| `useState`, `useEffect`, `useRef`, `useMemo`, `useId`, `useSyncExternalStore`, `forwardRef` | `react` | Hooks and refs |
| `ViewTransition` | `react` (canary types) | Route crossfade |
| `createPortal` | `react-dom` | Overlays in `document.body` |
| `useRouter`, `useParams`, `usePathname` | `next/navigation` | Navigation and params (App Router) |
| `Link` | `next/link` | Client navigation |
| `Metadata`, `Viewport`, `MetadataRoute`, `NextConfig` | `next` (types) | Typed metadata/manifest/config |
| `Geist`, `Geist_Mono` | `next/font/google` | Fonts |
| `withSerwistInit` | `@serwist/next` | Wrap the Next config |
| `Serwist`, `PrecacheEntry`, `SerwistGlobalConfig` | `serwist` | Service worker |
| Icons (`Plus`, `Trash2`, `WifiOff`, …) | `lucide-react` | Icons |
| `Command*` | `cmdk` | **Unused** imports in `CreateTransactionModal` |

## Frontend directives

| Directive | Meaning |
|---|---|
| `"use client"` | This module (and its imports) run in the browser |
| `/// <reference types="react/canary" />` | Load React canary type definitions (for `ViewTransition`) |
