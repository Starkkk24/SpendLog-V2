# 04 — Login and Signup Implementation

> **Module:** 05 Authentication & Security · **Source files:** [login/page.tsx](../../frontend/app/%28auth%29/login/page.tsx), [signup/page.tsx](../../frontend/app/%28auth%29/signup/page.tsx), [services/auth.ts](../../frontend/services/auth.ts), [lib/api.ts](../../frontend/lib/api.ts), [views.py:28-59](../../backend/accounts/views.py#L28-L59), [serializers.py:7-31](../../backend/accounts/serializers.py#L7-L31)

---

## 1. The login lifecycle, end to end

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant P as LoginPage
    participant S as services/auth.login
    participant AX as lib/api.ts
    participant D as Django (LoginAPI)
    participant DB as auth_user
    participant LS as localStorage

    U->>P: type username + password, press Login
    P->>P: handleSubmit: preventDefault, setLoading(true)
    P->>S: login(username.trim(), password)
    S->>AX: api.post("/login/", {username, password})
    AX->>AX: request interceptor: add Bearer header if an old access token exists
    AX->>D: POST /login/
    D->>D: JWTAuthentication (only if a header was sent)
    D->>DB: authenticate(): load user, compare password hash
    alt valid
        D->>D: RefreshToken.for_user(user) (+ OutstandingToken row)
        D-->>AX: 200 {access, refresh}
        AX-->>S: response
        S->>LS: setItem("access"), setItem("refresh")
        S-->>P: data
        P->>P: router.push("/transactions")
    else invalid
        D-->>AX: 401 {"error": "Invalid credentials"}
        AX->>AX: response interceptor: 401, not retried, not /refresh/
        AX->>LS: getItem("refresh") → null (fresh browser)
        AX->>LS: remove tokens
        AX->>AX: window.location.href = "/login"  (full reload!)
        AX-->>S: rejects
        S-->>P: throws
        P->>U: toast.error("Invalid username or password") — then the reload wipes it
    end
    P->>P: finally: setLoading(false)
```

> **Watch out (F19) — wrong password reloads the login page.** `LoginAPI` answers a bad password with **401**. The response interceptor in `lib/api.ts` treats *every* 401 (except on `/refresh/`) as an expired session. With no refresh token stored — the normal case on the login page — it clears storage and assigns `window.location.href = "/login"`, which reloads the page you are already on. The page's `catch` still calls `toast.error(...)`, but the reload discards the toast and the typed username, so the user most likely just sees the form flash and empty itself. Verified (code) by tracing [lib/api.ts:29-47](../../frontend/lib/api.ts#L29-L47); the visual effect in a browser is inferred. Fixes: return **400** for bad credentials in `LoginAPI`, or skip the refresh logic for `/login/` and `/signup/` in the interceptor (the same guard that already exists for `/refresh/`).

### Step-by-step with code

**1–2. The form** ([login/page.tsx:21-38](../../frontend/app/%28auth%29/login/page.tsx#L21-L38))

```tsx
async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();          // stop the browser's own form submission (a full page reload)
    setLoading(true);                // the Button shows a spinner and is disabled
    try {
        await login(username.trim(), password);
        router.push("/transactions");
    } catch (error) {
        console.error(error);
        toast.error("Invalid username or password");
    } finally {
        setLoading(false);
    }
}
```

The inputs are controlled (`value={username}` + `onChange`). `PasswordInput` toggles `type="password"`/`"text"` for the eye button. The username is trimmed; the password is not.

**3–4. The service** ([services/auth.ts:3-12](../../frontend/services/auth.ts#L3-L12))

```ts
export async function login(username: string, password: string){
    const response = await api.post("/login/", { username, password });
    localStorage.setItem("access", response.data.access);
    localStorage.setItem("refresh", response.data.refresh);
    return response.data;
}
```

The service, not the page, owns token storage. Any page that logs someone in gets the same behaviour.

**5–9. The backend** — `LoginAPI.post`, explained line by line in [04_BACKEND/05_CLASS_BASED_VIEWS_AND_APIVIEW.md §4](../04_BACKEND/05_CLASS_BASED_VIEWS_AND_APIVIEW.md).

**10–12. Afterwards** — every later request carries the access token, added by the request interceptor:

```ts
// lib/api.ts:11-21
api.interceptors.request.use((config) => {
    if (typeof window !== "undefined") {            // localStorage only exists in the browser
        const token = localStorage.getItem("access");
        if (token) {
            config.headers.Authorization = `Bearer ${token}`;
        }
    }
    return config;
});
```

…and Django identifies the user from it on every protected request (`JWTAuthentication` → `request.user`).

### Any login failure looks the same

The page shows "Invalid username or password" for *every* error, including a network failure or a 500. That is safe (no information leak) but can mislead while debugging — check the console, where the real error is logged.

## 2. The signup lifecycle

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant P as SignupPage
    participant S as services/auth.signup
    participant D as SignupAPI
    participant Z as SignupSerializer
    participant DB as auth_user
    U->>P: username, password, confirm → Sign Up
    P->>P: setErrors({}), setLoading(true)
    P->>S: signup(username.trim(), password, password2)
    S->>D: POST /signup/
    D->>Z: SignupSerializer(data).is_valid()
    Z->>Z: username: required, valid chars, ≤150, unique
    Z->>Z: validate(): password == password2
    alt valid
        D->>Z: save() → create(): create_user (hash)
        Z->>DB: INSERT
        D-->>P: 201 {"message": "User created successfully"}
        P->>U: toast.success, router.push("/login")
    else invalid
        D-->>P: 400 {"username": [...]} and/or {"password": [...]}
        P->>P: setErrors({username: data.username?.[0], password: data.password?.[0]})
        P->>U: messages under the fields
    end
```

The error mapping ([signup/page.tsx:42-51](../../frontend/app/%28auth%29/signup/page.tsx#L42-L51)):

```tsx
} catch (error) {
    if (axios.isAxiosError(error)) {
        const data = error.response?.data;
        setErrors({
            username: data?.username?.[0],      // e.g. "A user with that username already exists."
            password: data?.password?.[0],      // e.g. "Password do not match."
        });
    } else {
        console.log("Unexpected error:", error);
    }
}
```

`axios.isAxiosError` distinguishes an HTTP error (with a response) from a coding error. The optional chaining (`?.`) keeps it safe when a field has no error. The password error is shown under **Confirm password** (the `Field` with `error={errors.password}`).

> **Note:** signup does not log the user in. A smoother flow would call `login()` right after a successful signup.

## 3. Interaction with the refresh interceptor (F7)

Because the request interceptor attaches *any* stored access token, a login attempt from a browser that still holds an expired token sends `Authorization: Bearer <expired>`. `JWTAuthentication` runs even on `AllowAny` views and rejects it with **401** before `LoginAPI` runs (Verified (run)). Then the response interceptor:

1. sees a 401 on a non-refresh URL → tries `POST /refresh/` with the stored refresh token;
2. if that succeeds, retries the login with a fresh access token → login works;
3. if refresh returns 4xx → clears both tokens and does `window.location.href = "/login"` → the page reloads and the next attempt (no token) works;
4. if there is no refresh token → clears tokens and redirects.

So the user rarely notices, but it explains odd double requests in the Network tab. Two clean fixes: `authentication_classes = []` on `LoginAPI`/`SignupAPI`, or skip the header for `/login/` and `/signup/` in the request interceptor.

## 4. Where the login state is checked on the frontend

| Place | Check | Effect |
|---|---|---|
| [app/page.tsx:11-17](../../frontend/app/page.tsx#L11-L17) | `localStorage.getItem("access")` exists | `router.replace("/transactions")` — skip the landing page |
| `lib/api.ts` response interceptor | 401 and session cannot be refreshed | Clear tokens, full reload to `/login` |
| `/dashboard` (legacy) | `useQuery(["protectedData"])` fails | `router.push("/login")` |

Details: [07_FRONTEND_ROUTE_PROTECTION.md](07_FRONTEND_ROUTE_PROTECTION.md).

## Check yourself
1. Which file writes the tokens to `localStorage`, and why there rather than in the page?
2. What does `event.preventDefault()` prevent?
3. Why does signup show the password-mismatch message under the confirm field?
4. Describe what happens when you log in with an expired token still stored.

## Related chapters
- [09_FEATURE_WALKTHROUGHS/01_AUTHENTICATION_SESSION.md](../09_FEATURE_WALKTHROUGHS/01_AUTHENTICATION_SESSION.md)
- [05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md](05_TOKEN_LIFECYCLE_REFRESH_AND_LOGOUT.md)
