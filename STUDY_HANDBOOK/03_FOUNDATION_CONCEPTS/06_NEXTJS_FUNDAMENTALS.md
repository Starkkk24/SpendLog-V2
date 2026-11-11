# 06 — Next.js Fundamentals

> **Module:** 03 Foundation Concepts · **Read time:** 25 minutes · **Version:** Next.js 16.2.4 (App Router) · **Checked against:** the docs shipped in `frontend/node_modules/next/dist/docs/`

`frontend/AGENTS.md` warns: *"This is NOT the Next.js you know."* Next.js 16 renamed and changed several things. Everything below was checked against the version-matched docs bundled with the project.

---

## 1. What Next.js adds to React

| Feature | What it does | In SpendLog |
|---|---|---|
| File-based routing (App Router) | Folders under `app/` become URLs | `app/(main)/contacts/[id]/page.tsx` → `/contacts/4` |
| Layouts | Shared UI that wraps child routes and persists across navigation | `app/layout.tsx`, `app/(main)/layout.tsx` |
| Server and client components | Components render on the server by default; `"use client"` opts into the browser | Almost every SpendLog page is a client component |
| Metadata API | `export const metadata` and `viewport` produce `<head>` tags | Title, theme colour, manifest link in `app/layout.tsx` |
| Special files | `manifest.ts`, `icon.svg`, `apple-icon.png`, `favicon.ico` become routes/tags automatically | PWA manifest and icons |
| Fonts | `next/font/google` self-hosts Google fonts | Geist and Geist Mono |
| Client navigation | `<Link>` and `useRouter()` change pages without a full reload | Bottom nav, row taps |
| Build tooling | Bundling, TypeScript, Tailwind via PostCSS | `next build --webpack` |
| Environment variables | `NEXT_PUBLIC_*` values are inlined into browser code **at build time** | `NEXT_PUBLIC_API_URL` |

## 2. App Router conventions used in SpendLog

| Convention | Meaning | SpendLog |
|---|---|---|
| `page.tsx` | Makes a folder publicly reachable as a route | every route |
| `layout.tsx` | Wraps that folder's pages | root and `(main)` |
| `[id]` folder | Dynamic segment; the value is available as a param | `contacts/[id]`, `transactions/[id]` |
| `(name)` folder | **Route group**: organises files, not part of the URL | `(auth)`, `(main)` |
| `manifest.ts` | Generates `/manifest.webmanifest` | yes |

> From the bundled docs: route groups are "for organizational purposes and should **not be included** in the route's URL path", and can be used for "opting specific route segments into sharing a layout, while keeping others out." That is exactly how SpendLog uses `(main)` — those pages get the bottom navigation; `(auth)` pages do not.

## 3. Server vs client components

By default, App Router components are **server components**: they run on the server (or at build time) and send HTML. They cannot use `useState`, `useEffect`, browser APIs or event handlers.

Adding `"use client"` at the top of a file makes it (and everything it imports) a **client component** that also runs in the browser.

SpendLog's choice: pages are client components because they:
- read tokens from `localStorage` (via the Axios interceptor),
- use `useQuery`, `useState`, `useRouter`, `useParams`.

**Consequence:** SpendLog does not use server-side data fetching at all. The server sends the page shell; the browser fetches data from Django after it loads. See [06_FRONTEND/02_NEXTJS_APP_ROUTER.md](../06_FRONTEND/02_NEXTJS_APP_ROUTER.md) for the trade-offs.

## 4. Dynamic route params: two ways

The Next 16 docs show server pages receiving `params` as a **Promise**:

> *From the bundled docs (`dynamic-routes.md`):*
> ```tsx
> export default async function Page({ params }: { params: Promise<{ slug: string }> }) {
>   const { slug } = await params
> }
> ```

SpendLog's client pages use the hook instead, which returns plain values:

```tsx
// frontend/app/(main)/transactions/[id]/page.tsx
const params = useParams();
const transactionId = Number(params.id);    // "12" → 12
```

`Number()` is needed because URL params are strings; `enabled: Number.isInteger(transactionId) && transactionId > 0` then stops the query for nonsense URLs like `/transactions/abc`.

## 5. Navigation

| Tool | Used in | Effect |
|---|---|---|
| `<Link href="/contacts/4">` | BottomNav, contact rows, split rows | Client-side navigation with prefetching |
| `router.push(path)` | After login, row taps on the transactions list, after delete | Navigate in code; adds a history entry |
| `router.replace(path)` | Landing page redirect when already logged in | Navigate without a history entry (Back does not return to `/`) |
| `window.location.href = "/login"` | `lib/api.ts` when the session ends | **Full page reload** — clears all in-memory state, including the query cache |
| `<a href="/">` | Offline page "Try again" | Deliberate full reload so the network is retried (ESLint flags it, see below) |

> **Watch out:** ESLint reports `@next/next/no-html-link-for-pages` on the offline page's `<a href="/">`. Here the plain anchor is arguably *correct*: when offline, a full reload is exactly what "Try again" should do. If you "fix" it to `<Link>`, client-side navigation may not retry the network the same way.

## 6. Middleware is now "Proxy" — and SpendLog has neither

> *From the bundled docs (`16-proxy.md`):* "Starting with Next.js 16, Middleware is now called Proxy to better reflect its purpose." The file is `proxy.ts` at the project root. The docs add that it "should not be used as a full session management or authorization solution."

SpendLog has no `proxy.ts` (or `middleware.ts`). Its route protection happens in the browser instead — see [05_AUTHENTICATION_AND_SECURITY/07_FRONTEND_ROUTE_PROTECTION.md](../05_AUTHENTICATION_AND_SECURITY/07_FRONTEND_ROUTE_PROTECTION.md). Because tokens are in `localStorage` (not cookies), a proxy *could not* see them anyway: proxies run on the server and only receive cookies and headers.

## 7. Turbopack vs Webpack

> *From the bundled docs (`installation.md`):* "Turbopack is now the default bundler. To use Webpack run `next dev --webpack` or `next build --webpack`."

SpendLog's `package.json` scripts pass `--webpack`. The reason is *inferred*: `@serwist/next` hooks into the Webpack build to generate `public/sw.js`.

## 8. `NEXT_PUBLIC_` variables are frozen at build time

> *From the bundled docs (`environment-variables.md`):* "After being built, your app will no longer respond to changes to these environment variables… all `NEXT_PUBLIC_` variables will be frozen with the value evaluated at build time."

So changing `NEXT_PUBLIC_API_URL` in Vercel requires a **redeploy**. Locally, it comes from `frontend/.env.local`.

## 9. Experimental features turned on

```ts
// frontend/next.config.ts
experimental: {
    // Crossfade between routes (see <ViewTransition> in app/(main)/layout.tsx).
    viewTransition: true,
},
```

`app/(main)/layout.tsx` wraps pages in React's `<ViewTransition>` (from the `react/canary` types) so route changes crossfade in browsers that support the View Transitions API.

## Check yourself
1. Which URL does `app/(main)/transactions/[id]/page.tsx` serve, and why is `(main)` not in it?
2. Why can't SpendLog use a `proxy.ts` to protect routes as it stores tokens today?
3. Why does `lib/api.ts` use `window.location.href` instead of `router.push` when the session ends?
4. What must you do after changing `NEXT_PUBLIC_API_URL` on Vercel?

## Related chapters
- [06_FRONTEND/02_NEXTJS_APP_ROUTER.md](../06_FRONTEND/02_NEXTJS_APP_ROUTER.md)
- [08_PWA/02_SPENDLOG_PWA_IMPLEMENTATION.md](../08_PWA/02_SPENDLOG_PWA_IMPLEMENTATION.md)
