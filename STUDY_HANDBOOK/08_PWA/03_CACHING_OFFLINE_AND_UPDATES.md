# 03 — Caching, Offline Behaviour and Updates

> **Module:** 08 PWA · **Source:** [app/sw.ts](../../frontend/app/sw.ts), [next.config.ts](../../frontend/next.config.ts) · This is the PWA lifecycle diagram for the handbook.

---

## 1. What is cached and what is not

| Resource | Cached by the service worker? | Why |
|---|---|---|
| JS chunks, CSS, fonts under `/_next/static/` | **Yes** — precached at install, versioned by content hash | Immutable build files; safe and fast |
| `/offline` page | **Yes** — precached (`revision: "1"`) | Must work without a network |
| App pages (`/transactions`, `/contacts/4`, …) | **No** | `sw.ts`: "authenticated pages … must not be cached"; navigations always use the network |
| API responses (Render) | **No** — `runtimeCaching: []` | Private financial data must never outlive a session on a shared device; must never be stale |
| `/manifest.webmanifest`, `public/icons/*` | **No** — the committed build's precache list contains only `/_next/static/…` files and `/offline` (Verified (code)) | Not needed offline; the browser keeps installed-app icons itself |

Two other caches exist that are **not** the service worker:

| Cache | Contains | Lifetime |
|---|---|---|
| Browser HTTP cache | Static files per their `Cache-Control` headers | Browser-managed |
| TanStack Query (memory) | API data | Until reload / `queryClient.clear()` / `gcTime` |

## 2. Behaviour in each network situation

| Situation | What the user sees |
|---|---|
| Online | Normal app; code served from precache when possible |
| Offline, app already open, tap a bottom-nav tab | *Inferred from how the App Router works:* if Next.js already prefetched that route, it renders from memory and its `useQuery` fails → error state with Retry (cached query data may still show). If not, the router's fetch for the route fails and Next.js falls back to a full navigation, which the service worker answers with `/offline` |
| Offline, open the installed app / reload / type a URL | Navigation fails → service worker serves **`/offline`** |
| Offline, try to create a transaction | The POST fails; nothing is queued. Create modal logs the error; no data is saved |
| Back online | `reloadOnOnline` (Serwist default) reloads the page; queries refetch |

> **Do not claim** SpendLog supports offline transaction creation or offline viewing of balances — the code does neither.

## 3. The PWA lifecycle in SpendLog

```mermaid
sequenceDiagram
    autonumber
    participant B as Browser
    participant V as Vercel
    participant SW as Service worker (/sw.js)
    participant C as Cache Storage
    participant API as Django API

    B->>V: first visit (production build)
    V-->>B: HTML + JS
    B->>B: @serwist/next registers /sw.js
    B->>V: GET /sw.js
    SW->>C: install: precache build files + /offline
    SW->>SW: skipWaiting() → activate; clientsClaim() → control this tab
    Note over B,SW: Later requests
    B->>SW: GET /_next/static/chunks/x.js
    SW->>C: precache hit → respond
    B->>SW: GET API (cross-origin, Render)
    SW->>API: passes through (no runtime route matches)
    API-->>B: JSON
    Note over B,SW: Offline
    B->>SW: navigate /transactions
    SW->>V: network (navigation preload)
    V--xSW: fails
    SW->>C: fallback /offline
    SW-->>B: offline page
    Note over B,SW: New deploy
    B->>V: GET /sw.js (byte-different)
    SW->>C: new worker precaches new hashed files
    SW->>SW: skipWaiting + clientsClaim → new worker controls tabs; old precache cleaned
```

## 4. Updates

When you deploy, `next build` produces new hashed chunk names and a new `sw.js` whose precache list differs. The browser checks `/sw.js` on navigations (at least every 24 hours by spec) and installs the new worker when its bytes differ.

| SpendLog setting | Effect on updates |
|---|---|
| `skipWaiting: true` | No "close all tabs to update" — the new worker activates immediately |
| `clientsClaim: true` | It controls open tabs at once |
| *Trade-off* | An open tab is running *old* JavaScript while the new worker serves *new* files. With content-hashed chunk names this is usually fine; if an old page lazily requests a chunk that no longer exists, a reload fixes it. SpendLog shows no "new version available" prompt |

The `/offline` entry only updates when its `revision` changes — remember to bump `"1"` if you edit the offline page.

## 5. If you wanted more offline support (design notes)

| Goal | Approach | Cost / risk |
|---|---|---|
| Show last-seen data offline | Runtime caching of GET API calls (network-first), or persisting the TanStack cache to IndexedDB | Must clear on logout; stale balances could mislead; privacy on shared devices |
| Record expenses offline | Store pending POSTs in IndexedDB; sync with Background Sync when online | Conflict handling (e.g. a contact deleted meanwhile), duplicate prevention, UI for "pending" items |
| Update prompt | Listen for the new worker and show a toast with "Reload" | Small |

The current choice (shell only, no data) is the simplest *correct* option for a money app.

## Related chapters
- [01_PWA_FUNDAMENTALS.md](01_PWA_FUNDAMENTALS.md)
- [02_SPENDLOG_PWA_IMPLEMENTATION.md](02_SPENDLOG_PWA_IMPLEMENTATION.md)
- [06_FRONTEND/06_TANSTACK_QUERY_AND_CACHE.md](../06_FRONTEND/06_TANSTACK_QUERY_AND_CACHE.md)
