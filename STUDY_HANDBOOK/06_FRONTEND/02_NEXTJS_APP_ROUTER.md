# 02 — The Next.js App Router in SpendLog

> **Module:** 06 Frontend · **Source files:** [app/layout.tsx](../../frontend/app/layout.tsx), [app/providers.tsx](../../frontend/app/providers.tsx), [app/(main)/layout.tsx](../../frontend/app/%28main%29/layout.tsx), every `page.tsx` · **Prerequisites:** [03_FOUNDATION_CONCEPTS/06_NEXTJS_FUNDAMENTALS.md](../03_FOUNDATION_CONCEPTS/06_NEXTJS_FUNDAMENTALS.md)

---

## 1. Route map

```mermaid
flowchart TD
    root["app/layout.tsx (root layout)"] --> home["/ · app/page.tsx"]
    root --> offline["/offline · app/offline/page.tsx"]
    root --> auth["(auth) — no layout of its own"]
    auth --> login["/login"]
    auth --> signup["/signup"]
    root --> main["(main)/layout.tsx · FetchProgress + ViewTransition + BottomNav"]
    main --> contacts["/contacts"]
    main --> contact["/contacts/[id]"]
    main --> txs["/transactions"]
    main --> tx["/transactions/[id]"]
    main --> profile["/profile"]
    main --> legacy["/dashboard · /transactions/new · /transactions/[id]/edit (legacy)"]
```

**What to notice:** the `(main)` group exists to give its pages one shared layout (the bottom navigation and the fetch progress bar). The `(auth)` group has no layout file; it only keeps the login and signup folders together.

## 2. The root layout, line by line

```tsx
// frontend/app/layout.tsx
import type { Metadata, Viewport } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";
import Providers from "./providers";

const geistSans = Geist({ variable: "--font-geist-sans", subsets: ["latin"] });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "SpendLog",
  description: "Track expenses and split bills with ease.",
  applicationName: "SpendLog",
  manifest: "/manifest.webmanifest",
  appleWebApp: { capable: true, statusBarStyle: "black-translucent", title: "SpendLog" },
};

export const viewport: Viewport = {
  themeColor: "#2C302E",
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
```

| Part | Effect |
|---|---|
| `next/font/google` | Downloads the fonts at build time and serves them from the app's own domain; exposes them as CSS variables used by `--font-sans` in `globals.css` |
| `import "./globals.css"` | Tailwind + design tokens, loaded once for the whole app |
| `metadata` | Becomes `<title>`, `<meta name="description">`, `<link rel="manifest">`, Apple web-app tags |
| `viewport.themeColor` | Colours the phone's status bar/browser chrome |
| `viewportFit: "cover"` | Lets the app draw under the iPhone notch; `pt-safe`/`pb-safe` utilities then add `env(safe-area-inset-*)` padding |
| `children` | The current route's layout/page |
| No `"use client"` | A server component — it renders on the server and contains no interactive code |

## 3. `Providers` — the client boundary

```tsx
// frontend/app/providers.tsx
"use client";

export default function Providers({ children }: { children: React.ReactNode }) {
    const [queryClient] = useState(
        () =>
            new QueryClient({
                defaultOptions: {
                    queries: {
                        staleTime: 2 * 60 * 1000, // 2 minutes
                        gcTime: 10 * 60 * 1000,   // 10 minutes
                        refetchOnWindowFocus: true,
                        retry: 1,
                    },
                },
            })
    );

    return (
        <QueryClientProvider client={queryClient}>
            {children}
            <Toaster />
            <ReactQueryDevtools initialIsOpen={false} />
        </QueryClientProvider>
    );
}
```

| Detail | Why |
|---|---|
| `"use client"` | `QueryClientProvider` uses React context and state, which only work in client components |
| `useState(() => new QueryClient(...))` | Create the client **once** per browser tab. Writing `new QueryClient()` directly in the component body would create a fresh, empty cache on every render |
| `<Toaster />` here | One global toast host |
| `<ReactQueryDevtools />` | The floating TanStack Query inspector. The package renders nothing in production builds by default, so it is safe to leave in *(per TanStack's documented behaviour)* |

Options explained in [06_TANSTACK_QUERY_AND_CACHE.md](06_TANSTACK_QUERY_AND_CACHE.md).

## 4. The `(main)` layout

```tsx
// frontend/app/(main)/layout.tsx
/// <reference types="react/canary" />
import { ViewTransition } from "react";
import BottomNav from "@/components/navigation/BottomNav";
import FetchProgress from "@/components/navigation/FetchProgress";

export default function MainLayout({ children }: Readonly<{ children: React.ReactNode }>) {
    return (
        <div className="min-h-dvh bg-sp-bg pb-nav text-sp-text">
            <FetchProgress />
            <ViewTransition>{children}</ViewTransition>
            <BottomNav />
        </div>
    );
}
```

| Element | Role |
|---|---|
| `/// <reference types="react/canary" />` | Brings in TypeScript types for React features not yet in the stable types (`ViewTransition`) |
| `pb-nav` | Bottom padding so content never hides behind the fixed tab bar |
| `FetchProgress` | A thin top bar while *any* query is fetching (`useIsFetching() > 0`), shown only after 250 ms so cache hits do not flash it |
| `ViewTransition` | Crossfade between pages (enabled by `experimental.viewTransition` in `next.config.ts`) |
| `BottomNav` | Three tabs; the active one is found with `pathname.startsWith(item.href)` |

Layouts **persist** across navigations inside the group: moving from `/contacts` to `/transactions` re-renders only the page, not the bottom nav.

## 5. Pages are client components that fetch after load

Every page under `(main)` starts with `"use client"` and loads data with `useQuery`. Rendering sequence for a first visit to `/contacts`:

1. Vercel returns HTML for the layout and the page's *initial* render: `isPending` is true, so a skeleton.
2. JavaScript loads and hydrates the page.
3. `useQuery(["contacts"])` runs → Axios → Django.
4. Data arrives → re-render with the list.

**Trade-offs of this choice:**

| Benefit | Cost |
|---|---|
| Simple mental model: all data code runs in the browser, with the token in `localStorage` | First paint shows skeletons, not data |
| Works with static hosting; no server code calls Django | No server-side rendering of private data (also a privacy benefit) |
| TanStack Query caches across navigations | Search engines see nothing (irrelevant for a private app) |

## 6. Dynamic segments with `useParams`

```tsx
// app/(main)/contacts/[id]/page.tsx
const params = useParams();
const contactId = Number(params.id);
...
enabled: Number.isFinite(contactId) && contactId > 0,
```

`enabled: false` stops the query for invalid URLs such as `/contacts/abc`; the page then shows its error/empty state.

## 7. Navigation patterns used

| Pattern | Where | Why |
|---|---|---|
| `<Link href>` | BottomNav, contact rows, split names, profile pending list | Prefetch + client navigation |
| `router.push()` | Transaction rows (`<button>`), after login, after delete, back buttons | Navigation from event handlers |
| `router.replace("/transactions")` | Landing page when a token exists | Do not leave `/` in history |
| `window.location.href = "/login"` | `lib/api.ts` | Full reload clears memory (outside React) |

## 8. Special files

| File | Becomes |
|---|---|
| `app/manifest.ts` | `/manifest.webmanifest` |
| `app/icon.svg` | `<link rel="icon">` |
| `app/apple-icon.png` | `<link rel="apple-touch-icon">` |
| `app/favicon.ico` | `/favicon.ico` |

## Related chapters
- [03_COMPONENTS_STATE_PROPS_AND_HOOKS.md](03_COMPONENTS_STATE_PROPS_AND_HOOKS.md)
- [08_PWA/02_SPENDLOG_PWA_IMPLEMENTATION.md](../08_PWA/02_SPENDLOG_PWA_IMPLEMENTATION.md)
