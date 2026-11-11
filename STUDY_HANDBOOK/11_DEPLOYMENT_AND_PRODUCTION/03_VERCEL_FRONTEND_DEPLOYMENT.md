# 03 — Vercel Frontend Deployment

> **Module:** 11 Deployment & Production · **Source:** [frontend/package.json](../../frontend/package.json), [next.config.ts](../../frontend/next.config.ts) · **Live URL (Verified (code) via CORS):** `https://spendlog-v2.vercel.app` · Dashboard settings: Not verifiable from repo

---

## 1. What Vercel does with the frontend

```mermaid
flowchart LR
    A["git push"] --> B["Vercel clones repo<br/>root directory: frontend (expected)"]
    B --> C["npm install (from package-lock.json)"]
    C --> D["npm run build → next build --webpack<br/>NODE_ENV=production"]
    D --> E["Serwist plugin compiles app/sw.ts → public/sw.js"]
    D --> F["NEXT_PUBLIC_API_URL inlined into JS"]
    D --> G["Build output: static assets + server functions"]
    G --> H["Global CDN + serverless runtime"]
```

| Step | Detail |
|---|---|
| Build command | `npm run build` → `next build --webpack` (from `package.json`) |
| Root directory | Must be `frontend` because `package.json` is there *(check in dashboard)* |
| Node version | Not pinned in the repo (`engines` missing) — Vercel's default is used |
| Output | Next.js output handled natively by Vercel |
| Service worker | Generated during this build (`disable` is false when `NODE_ENV === "production"`) |

## 2. The one environment variable

| Name | Used in | Must be |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | `lib/api.ts` (`baseURL` and the refresh URL) | The backend's public base URL **without** a trailing slash (the code appends `/refresh/` and services start with `/`) |

Because of the `NEXT_PUBLIC_` prefix it is **compiled into the JavaScript**. Changing it in Vercel does nothing until you **redeploy**. It is not secret — anyone can read it in the bundle.

## 3. Rendering on Vercel

Every SpendLog page is a client component, so Vercel serves a shell and the browser fetches data from Render. Server-side code on Vercel is limited to Next.js internals (route handling, the manifest route). No secrets are needed on Vercel.

## 4. Preview deployments and CORS

Vercel builds every branch/PR at a unique URL such as `https://spendlog-v2-<hash>-<team>.vercel.app`. Those origins are **not** in `CORS_ALLOWED_ORIGINS`, so a preview build cannot call the production API — the browser blocks responses. Options *(suggestions)*: point previews at a staging backend, or allow previews with `CORS_ALLOWED_ORIGIN_REGEXES` (carefully scoped).

## 5. What can go wrong

| Symptom | Likely cause |
|---|---|
| Every API call returns HTML / 404 | `NEXT_PUBLIC_API_URL` missing at build time |
| Requests go to `undefined/refresh/` | Same |
| "blocked by CORS policy" | The deployed origin is not in `CORS_ALLOWED_ORIGINS` |
| Old UI after deploy | Service worker update pending; reload once (with `skipWaiting`/`clientsClaim` it should take over quickly) |
| Build fails on Turbopack-specific errors | Remove `--webpack` only if Serwist supports Turbopack in your version |

## Related chapters
- [08_PWA/02_SPENDLOG_PWA_IMPLEMENTATION.md](../08_PWA/02_SPENDLOG_PWA_IMPLEMENTATION.md)
- [07_CORS_ALLOWED_HOSTS_AND_CSRF.md](07_CORS_ALLOWED_HOSTS_AND_CSRF.md)
