# 03 — Glossary

> **Module:** 00 Start Here · Each entry gives a plain definition and, where it applies, **where it shows up in SpendLog**.

Terms are grouped by area, then alphabetical.

---

## SpendLog domain terms

| Term | Definition | In SpendLog |
|---|---|---|
| **Balance** | Net money between you and a contact, counting only *unsettled* amounts. Positive means they owe you; negative means you owe them. | `ledger_balance()` in [views.py:342](../../backend/accounts/views.py#L342); Profile and contact pages |
| **Contact** | A person you track money with. Belongs to one user; cannot log in. | `Contact` model |
| **Direction** | For an individual transaction: `"lend"` (you gave money) or `"borrow"` (you received money). | `IndividualTransaction.direction` |
| **Individual transaction** | A one-to-one loan with a contact, not split. Shown as "Personal" in the UI. | `IndividualTransaction` model |
| **Ledger** | The combined list of expense splits and individual transactions between you and one contact. | `contact_ledger()` in [views.py:254](../../backend/accounts/views.py#L254) |
| **Open count** | Number of items with a remaining amount for a contact on the Profile page. | `open_count` in `profile_balance_view` |
| **Payer** | The one person who paid a transaction: you (`payer_user`) or a contact (`payer_contact`), never both. | `Transaction` model + `TransactionSerializer.validate` |
| **Real settlement** | Settlement on anyone *other than the payer*. The payer's own share is auto-settled at creation; that does not count. It is what locks the total and payer during editing. | `real_settlement_exists` in `TransactionSerializer.update`; `hasRealSettlement` in `EditTransactionModel.tsx` |
| **Remaining amount** | `amount − settled_amount`. Only this part counts toward balances. | Serializers and views |
| **Settle / Settle completely** | Record that some (or all) of a share has been paid back. | `settle_split_view`, `settle_individual_transaction_view` |
| **Settle all / Settle net balance** | Mark every open item with a contact as fully paid in one action. | `settle_contact_view` |
| **Settled amount** | How much of a share has been paid back. A number, so partial repayments are possible. | `settled_amount` fields |
| **Split** | One participant's share of a transaction. | `TransactionSplit` model |
| **Splittie** | The code's informal word for a participant in a split. | Toasts in `CreateTransactionModal`, comments in serializers |
| **Statement** | A shareable summary of ledger rows for a contact, filtered by status and date. | `statement_view`, `lib/statement.ts` |
| **Unsettle** | Reset an item's settled amount to 0. | `unsettle_split_view`, `unsettle_individual_transaction_view` |

## Web and HTTP

| Term | Definition | In SpendLog |
|---|---|---|
| **API** | Application Programming Interface: a set of URLs a program can call to get or change data. | The Django backend |
| **Base URL** | The fixed beginning of every API URL. | `NEXT_PUBLIC_API_URL` in `lib/api.ts` |
| **CORS** | Cross-Origin Resource Sharing. Browsers block a page on one origin from reading responses from another origin unless the server allows it. | `CORS_ALLOWED_ORIGINS` in settings.py |
| **Endpoint** | One URL + method combination, e.g. `POST /transactions/`. | 20 URL patterns in `urls.py` |
| **Header** | Key-value metadata on a request or response. | `Authorization: Bearer …` |
| **HTTP method** | The verb of a request: GET (read), POST (create/action), PATCH (partial update), DELETE (remove). | Listed in each `@api_view([...])` |
| **JSON** | JavaScript Object Notation, the text format used for request and response bodies. | Every API response |
| **Origin** | Scheme + host + port, e.g. `https://spendlog-v2.vercel.app`. | CORS list |
| **Query parameter** | Key-value pairs after `?` in a URL. | `?settled=true`, `?status=all&from=…` |
| **REST** | A style of API design where URLs name resources and methods say what to do with them. | `/contacts/` vs `/contacts/5/` |
| **Status code** | A three-digit number describing the result: 200 OK, 201 Created, 204 No Content, 400 Bad Request, 401 Unauthorized, 403 Forbidden, 404 Not Found, 500 Server Error. | Every view |

## Python

| Term | Definition | In SpendLog |
|---|---|---|
| **Class** | A blueprint for creating objects that bundle data and functions. | `class Contact(models.Model)` |
| **Context manager** | An object used with `with` that runs setup and cleanup code automatically. | `with transaction.atomic():` |
| **Decimal** | Exact decimal number type; avoids floating-point rounding errors with money. | `Decimal(str(value))` in `parse_amount()` (used by the settle views); `DecimalField` |
| **Decorator** | A function that wraps another function to add behaviour, written `@name` above it. | `@api_view`, `@permission_classes`, `@admin.register` |
| **Dictionary** | Key-value collection, `{"key": value}`. | Ledger rows in `contact_ledger` |
| **Exception** | An error object that interrupts normal flow until caught with `try/except`. | `TransactionSplit.DoesNotExist` |
| **Inheritance** | A class taking on the attributes and methods of a parent class. | `LoginAPI(APIView)` |
| **Method** | A function defined inside a class. | `def post(self, request)` |
| **Module** | A `.py` file that can be imported. | `accounts.views` |
| **`self`** | The first parameter of an instance method; refers to the object the method was called on. | `self.context`, `self.instance` in serializers |

## Django and DRF

| Term | Definition | In SpendLog |
|---|---|---|
| **App** | A Django package containing models, views, etc. for one area. | `accounts` |
| **APIView** | DRF's base class for class-based API views. | `LoginAPI`, `SignupAPI`, `LogoutAPI` |
| **Authentication class** | DRF code that identifies the user from the request. | `JWTAuthentication` |
| **`context`** | A dictionary of extra information passed into a serializer. | `context={"request": request}` |
| **Migration** | A Python file describing a database schema change. | `accounts/migrations/0001`–`0007` |
| **Model** | A Python class that maps to a database table. | `models.py` |
| **ModelSerializer** | A serializer that builds its fields automatically from a model. | All SpendLog serializers |
| **ORM** | Object-Relational Mapper: write Python, get SQL. | `Contact.objects.filter(owner=user)` |
| **Permission class** | DRF code that decides whether an identified user may proceed. | `IsAuthenticated` |
| **Project** | The Django configuration package. | `backend/backend/` |
| **QuerySet** | A lazy, chainable description of a database query. | `get_user_transactions()` returns one |
| **`request.user`** | The authenticated user (or `AnonymousUser`) for this request. | Used in every protected view |
| **Serializer** | Converts model instances to JSON-ready data and validates incoming data. | `serializers.py` |
| **`validated_data`** | The cleaned input dictionary after `is_valid()` succeeds. | `create(self, validated_data)` |
| **View** | The function or class that handles a request and returns a response. | `views.py` |

## Authentication

| Term | Definition | In SpendLog |
|---|---|---|
| **Access token** | Short-lived JWT sent on every API request. | 10 minutes |
| **Authentication** | Proving *who* you are. | `JWTAuthentication`, `authenticate()` |
| **Authorization** | Deciding *what* you are allowed to do. | `IsAuthenticated`, ownership filters |
| **Bearer token** | A token sent as `Authorization: Bearer <token>`; whoever holds it is treated as the user. | `lib/api.ts` request interceptor |
| **Blacklist** | A server-side list of refresh tokens that may no longer be used. | `token_blacklist` app, `LogoutAPI` |
| **JWT** | JSON Web Token: `header.payload.signature`, signed so it cannot be altered without detection. | SimpleJWT |
| **Refresh token** | Long-lived token used only to obtain new access tokens. | 7 days, `/refresh/` |

## Frontend

| Term | Definition | In SpendLog |
|---|---|---|
| **App Router** | Next.js routing where folders under `app/` become URLs. | `frontend/app/` |
| **Client component** | A React component that runs in the browser; marked with `"use client"`. | Nearly every page |
| **Component** | A function that returns UI (JSX). | `Button`, `Sheet`, pages |
| **Hook** | A React function starting with `use` that adds state or behaviour. | `useState`, `useQuery`, `usePresence` |
| **Interceptor** | Axios code that runs before every request or after every response. | `lib/api.ts` |
| **Invalidate** | Mark cached query data as stale so it refetches. | `queryClient.invalidateQueries` |
| **JSX** | HTML-like syntax inside JavaScript/TypeScript. | Every `.tsx` file |
| **Layout** | A component that wraps all pages in a folder. | `app/layout.tsx`, `app/(main)/layout.tsx` |
| **Portal** | Rendering a component into a different DOM node (here, `document.body`). | `Sheet`, `Dialog` |
| **Props** | Inputs passed to a component. | `<Button size="lg" loading>` |
| **Query key** | The array that identifies a cached query. | `["transaction", id]` |
| **Route group** | A folder in parentheses that organises routes without adding to the URL. | `(auth)`, `(main)` |
| **Service layer** | Functions that wrap API calls so components do not build HTTP requests. | `frontend/services/` |
| **Stale time** | How long cached data is considered fresh. | 2 minutes |
| **State** | Data a component remembers between renders. | `useState(...)` |

## Database

| Term | Definition | In SpendLog |
|---|---|---|
| **Atomic transaction** | A group of database operations that all succeed or all roll back. (Not the same as SpendLog's `Transaction` model!) | `transaction.atomic()` |
| **CASCADE** | Deleting the parent deletes the children. | Deleting a `Transaction` deletes its splits |
| **Connection pooler** | A service that reuses database connections between many clients. | Supabase port 6543 *(inferred from the default port)* |
| **Constraint** | A database rule, e.g. uniqueness. | `unique_contact_per_owner` |
| **Foreign key** | A column that points to a row in another table. | `owner_id`, `transaction_id` |
| **N+1 problem** | Running 1 query for a list plus 1 more query per row. | Fixed by `get_user_transactions()` |
| **Primary key** | Unique ID column of a table. | `id` (BigAutoField) |
| **PROTECT** | Refuse to delete a parent row that still has children. | Contacts used in transactions |
| **`prefetch_related`** | Load related objects for many rows with one extra query per relation. | `splits__user`, `splits__contact` |
| **`select_related`** | Load a foreign-key object in the same query with a SQL JOIN. | `payer_user`, `payer_contact` |

## Deployment

| Term | Definition | In SpendLog |
|---|---|---|
| **Environment variable** | Configuration supplied by the host instead of the code. | `SECRET_KEY`, `NEXT_PUBLIC_API_URL`, … |
| **Gunicorn** | A production server that runs Django's WSGI application. | Render (start command not in repo) |
| **PWA** | Progressive Web App: a website that can be installed and can work partly offline. | `manifest.ts`, `sw.ts` |
| **Service worker** | Browser background script that can intercept network requests and serve cached files. | `public/sw.js` |
| **WhiteNoise** | Serves static files directly from the Python app. | settings.py middleware |
| **WSGI** | The standard interface between Python web apps and servers. | `backend/wsgi.py` |
