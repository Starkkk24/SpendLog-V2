# 01 — PWA Fundamentals

> **Module:** 08 PWA · **Read time:** 15 minutes · SpendLog's implementation: [02_SPENDLOG_PWA_IMPLEMENTATION.md](02_SPENDLOG_PWA_IMPLEMENTATION.md)

---

## 1. What a Progressive Web App is

A **PWA** is a website that browsers allow to behave more like an installed app:

| Capability | Requires | SpendLog has it? |
|---|---|---|
| Install to home screen, open full-screen without browser UI | A **web app manifest** + HTTPS (+ on some browsers, a service worker) | **Yes** |
| App icon and splash colours | Manifest `icons`, `background_color`, `theme_color` | **Yes** |
| Show something useful offline | A **service worker** that serves cached files | **Partly** — an offline page only |
| Load app code from cache (faster repeat visits) | Service worker precache | **Yes** (build assets) |
| Read data offline | Runtime caching of API responses or local storage of data | **No** (deliberately) |
| Create data offline and sync later | Background sync / local queue | **No** |
| Push notifications | Push API + server | **No** |

## 2. The web app manifest

A JSON file linked from the page (`<link rel="manifest" href="/manifest.webmanifest">`) describing the app: name, icons, start URL, display mode, colours. Browsers read it to offer "Install" / "Add to Home Screen".

| Key | Meaning |
|---|---|
| `name`, `short_name` | Full name and name under the icon |
| `start_url` | Page opened when the icon is tapped |
| `scope` | URLs that belong to the app |
| `display: "standalone"` | No browser address bar |
| `icons` | Images at several sizes; `purpose: "maskable"` marks an icon with safe padding that Android may crop to a circle or squircle |
| `theme_color`, `background_color` | Status bar colour; splash screen background |

## 3. The service worker

A **service worker** is a JavaScript file the browser runs in the background, separate from any page. Once installed, it sits between the app and the network and can intercept requests:

```mermaid
flowchart LR
    P["Page"] -- "fetch /_next/static/app.js" --> SW{"Service worker"}
    SW -- "in cache?" --> C[("Cache Storage")]
    SW -- "otherwise" --> N(("Network"))
    N -- "fails & is a navigation" --> O["/offline page from cache"]
```

### Lifecycle

| Phase | What happens |
|---|---|
| **Register** | A page calls `navigator.serviceWorker.register("/sw.js")` |
| **Install** | The new worker downloads and **precaches** a list of files |
| **Waiting** | If an older worker controls open tabs, the new one waits — unless it calls `skipWaiting()` |
| **Activate** | Old caches are cleaned up; with `clients.claim()` the worker controls open pages immediately |
| **Fetch** | Every request from controlled pages passes through its `fetch` handler |

## 4. Caching strategies (vocabulary)

| Strategy | Behaviour | Typical use |
|---|---|---|
| **Precache** | Files cached at install time, versioned by the build | App shell: JS, CSS, fonts |
| Cache-first | Use the cache; go to the network only if missing | Immutable assets |
| Network-first | Try the network; fall back to cache | Pages or data that should be fresh |
| Stale-while-revalidate | Serve cache immediately, update it in the background | Non-critical data |
| Network-only | Never cache | Private or rapidly-changing data — **SpendLog's API** |
| Offline fallback | If a navigation fails, serve a fixed page | **SpendLog's `/offline`** |

## 5. Three different things people call "offline support"

| | What it means | SpendLog |
|---|---|---|
| **App shell caching** | The code and styles load without the network | Yes (precache) |
| **API response caching** | Last-seen data shown offline | No |
| **Offline data persistence** | Data stored on the device (e.g. IndexedDB) and synced later | No |

Keeping these apart prevents the common mistake of saying "the app works offline" when only the shell does.

## Related chapters
- [02_SPENDLOG_PWA_IMPLEMENTATION.md](02_SPENDLOG_PWA_IMPLEMENTATION.md)
- [03_CACHING_OFFLINE_AND_UPDATES.md](03_CACHING_OFFLINE_AND_UPDATES.md)
