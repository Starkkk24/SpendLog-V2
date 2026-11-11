# 02 — SpendLog's PWA Implementation

> **Module:** 08 PWA · **Source files:** [app/manifest.ts](../../frontend/app/manifest.ts), [app/sw.ts](../../frontend/app/sw.ts), [next.config.ts](../../frontend/next.config.ts), [app/offline/page.tsx](../../frontend/app/offline/page.tsx), [app/layout.tsx](../../frontend/app/layout.tsx), `public/icons/*`, `public/sw.js` (generated) · **Introduced in:** `12f080b` (2026-10-17)

---

## 1. The files and how they connect

```mermaid
flowchart TD
    M["app/manifest.ts"] -->|"Next.js route"| MW["/manifest.webmanifest"]
    L["app/layout.tsx<br/>metadata.manifest, appleWebApp,<br/>viewport.themeColor"] -->|"&lt;link rel=manifest&gt;"| MW
    I["public/icons/icon-192.png<br/>icon-512.png<br/>icon-maskable-512.png"] --> MW
    SWS["app/sw.ts (source)"] -->|"next build --webpack<br/>@serwist/next plugin"| SWJ["public/sw.js (built)"]
    NC["next.config.ts<br/>withSerwistInit({...})"] -->|"configures"| SWJ
    NC -->|"adds /offline to precache"| SWJ
    REG["@serwist/next client code<br/>(register: true by default)"] -->|"navigator.serviceWorker.register('/sw.js')"| SWJ
    OFF["app/offline/page.tsx"] -->|"precached"| SWJ
```

## 2. The manifest

```ts
// frontend/app/manifest.ts
export default function manifest(): MetadataRoute.Manifest {
  return {
    id: "/",
    name: "SpendLog",
    short_name: "SpendLog",
    description: "Track expenses and split bills with ease.",
    start_url: "/",
    scope: "/",
    display: "standalone",
    background_color: "#2C302E",
    theme_color: "#2C302E",
    icons: [
      { src: "/icons/icon-192.png", sizes: "192x192", type: "image/png" },
      { src: "/icons/icon-512.png", sizes: "512x512", type: "image/png" },
      // Full-bleed version Android can crop to any shape.
      { src: "/icons/icon-maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
  };
}
```

| Choice | Effect |
|---|---|
| A `manifest.ts` function instead of a static JSON file | Next.js serves it at `/manifest.webmanifest` and TypeScript checks the keys (`MetadataRoute.Manifest`) |
| `start_url: "/"` | Opening the installed app hits the landing page, which redirects to `/transactions` when a token exists |
| `display: "standalone"` | Full-screen app window |
| Colours `#2C302E` | Same as `--sp-bg`, so the splash screen and status bar match the app |
| 192 + 512 icons + a maskable 512 | The sizes Chrome requires for installability, plus Android adaptive icons |

iOS uses its own tags, produced by `metadata.appleWebApp` in `layout.tsx` (`capable`, `statusBarStyle: "black-translucent"`, `title`) and `app/apple-icon.png`. `viewportFit: "cover"` lets the app draw behind the notch; the `pt-safe`/`pb-safe` utilities pad content by the safe-area insets.

## 3. The Serwist configuration

```ts
// frontend/next.config.ts
const withSerwist = withSerwistInit({
  swSrc: "app/sw.ts",
  swDest: "public/sw.js",
  disable: process.env.NODE_ENV !== "production",
  additionalPrecacheEntries: [
    { url: "/offline", revision: "1" },
  ],
});
export default withSerwist(nextConfig);
```

| Option | Meaning |
|---|---|
| `swSrc` | The TypeScript service worker to compile |
| `swDest` | Where the compiled worker is written — inside `public/`, so it is served at `/sw.js` |
| `disable` in development | `next dev` does not build or register a service worker (avoids stale caches while coding) |
| `additionalPrecacheEntries` | Add `/offline` (an HTML page) to the precache list. `revision: "1"` is its version: bump it when the offline page changes, or browsers keep the old copy |
| Defaults used (from the installed package's types) | `register: true` (auto-registration), `reloadOnOnline: true` (reload the page when the device comes back online), `cacheOnNavigation: false`, `swUrl: "/sw.js"` |

Why Webpack: `package.json` runs `next build --webpack`; the Serwist plugin hooks into the Webpack build *(inferred: Next 16 defaults to Turbopack)*.

## 4. The service worker, line by line

```ts
// frontend/app/sw.ts
import type { PrecacheEntry, SerwistGlobalConfig } from "serwist";
import { Serwist } from "serwist";

declare global {
  interface WorkerGlobalScope extends SerwistGlobalConfig {
    __SW_MANIFEST: (PrecacheEntry | string)[] | undefined;
  }
}

declare const self: ServiceWorkerGlobalScope;

const serwist = new Serwist({
  precacheEntries: self.__SW_MANIFEST,

  skipWaiting: true,
  clientsClaim: true,
  navigationPreload: true,

  fallbacks: {
    entries: [
      {
        url: "/offline",
        matcher({ request }) {
          return request.mode === "navigate";
        },
      },
    ],
  },

  // Deliberately no runtime caching:
  // authenticated pages and API responses must not be cached.
  runtimeCaching: [],
});

serwist.addEventListeners();
```

| Line(s) | Meaning |
|---|---|
| `declare global … __SW_MANIFEST` | TypeScript declaration for a placeholder the build replaces with the real precache list |
| `declare const self: ServiceWorkerGlobalScope` | In a worker, `self` is the worker's global scope (not `window`) |
| `precacheEntries: self.__SW_MANIFEST` | At build time Serwist injects the list of hashed build files (`/_next/static/chunks/…js`, CSS, fonts) plus `/offline` |
| `skipWaiting: true` | A new version activates immediately instead of waiting for all tabs to close |
| `clientsClaim: true` | The new worker takes control of already-open pages straight away |
| `navigationPreload: true` | The browser starts the network request for a navigation in parallel with booting the worker — faster page loads |
| `fallbacks` with `request.mode === "navigate"` | If a **page navigation** fails (offline), respond with the cached `/offline` page. Failed images, scripts or API calls get no fallback |
| `runtimeCaching: []` | **No caching of anything requested at runtime** — no pages, no API responses |
| `serwist.addEventListeners()` | Wire up `install`, `activate`, `fetch` and `message` handlers |

## 5. The offline page

```tsx
// frontend/app/offline/page.tsx (condensed)
export default function OfflinePage() {
  return (
    <main className="…">
      <WifiOff size={28} />
      <h1>You&apos;re offline</h1>
      <p>SpendLog needs an internet connection to load your expenses. Please reconnect and try again.</p>
      <a href="/">Try again</a>
    </main>
  );
}
```

A server component with no data and no hooks — it must render from cache without any API. "Try again" is a plain `<a>` so it performs a **full navigation**, which goes through the network again (ESLint's `no-html-link-for-pages` flags it; the plain link is deliberate here).

## 6. What the committed `public/sw.js` contains

`public/sw.js` is a build artifact, but it is tracked in git (F15). The committed copy was last regenerated in `5bac818` (2026-10-28), so it is **older than the current code** — harmless, because Vercel's `next build` regenerates it, but it adds noise to diffs and ESLint output. Its precache list (Verified (code), inspected during the audit) contains:

- `/_next/static/chunks/…` for every page — including the three legacy pages,
- CSS and the Geist font files,
- `/offline` with revision `"1"`.

It contains **no** HTML for app pages and **no** API URLs. Consider adding `/public/sw.js` (and the Serwist worker helper files, if any appear) to `frontend/.gitignore`.

## 7. Installability check-list

| Requirement | Met by |
|---|---|
| Served over HTTPS | Vercel |
| Manifest with name, icons 192 & 512, `start_url`, `display` | `app/manifest.ts` |
| Registered service worker with a fetch handler | Serwist (production only) |

> **Try it:** on the deployed site, open DevTools → Application → Manifest (should show no errors) and → Service Workers (should show `/sw.js` activated). Then use "Offline" in the Network panel and reload: you should see the "You're offline" page.

## Related chapters
- [03_CACHING_OFFLINE_AND_UPDATES.md](03_CACHING_OFFLINE_AND_UPDATES.md)
- [11_DEPLOYMENT_AND_PRODUCTION/03_VERCEL_FRONTEND_DEPLOYMENT.md](../11_DEPLOYMENT_AND_PRODUCTION/03_VERCEL_FRONTEND_DEPLOYMENT.md)
