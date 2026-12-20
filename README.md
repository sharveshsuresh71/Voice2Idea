# Voice Into Idea AI — Security Patch

This is a **security patch pack**, not a full copy of your application. It contains a hardened FastAPI entry point and Vercel security headers designed around the repository structure previously inspected.

## Contents

- `backend/app/main.py` — CORS configuration, API response security headers, request Content-Length limit, per-IP throttling for login/register/AI routes, and production-only hiding of FastAPI docs.
- `frontend/vercel.json` — browser security headers while preserving the SPA rewrite.
- `backend/.env.security.example` — production environment guidance.

## Install carefully

1. Make a backup or commit your current working project first.
2. Copy `backend/app/main.py` from this pack over `backend/app/main.py`.
3. Merge the headers from `frontend/vercel.json` into your existing Vercel config, or replace it if the existing config still only has the build/output/rewrite settings shown in the inspected repository.
4. Add `environment=production` to the backend Render environment variables. This hides `/docs`, `/redoc`, and `/openapi.json` in production.
5. Keep your existing `CORS_ORIGINS` value. It should list your stable production domain and any preview origin you intentionally use. The included preview regex only matches the observed `voice2-idea-...-shark20.vercel.app` pattern; verify that pattern against your own deployment URLs.
6. Redeploy the backend and frontend.

## Important limitations

- The included rate limiter is **in-memory and per process**. It is a useful baseline for a single Render instance, but it resets on restart and is not shared across multiple instances. For robust multi-instance protection, use Redis-backed rate limiting.
- The 1 MB body check uses `Content-Length`. Configure an upstream proxy/body limit too if you need to reject chunked uploads reliably.
- The CSP allows HTTPS connections because the app calls a separately hosted Render API and may load external HTTPS assets. If the UI depends on inline scripts or third-party scripts, test the policy and allow only exact required origins. Do not add `unsafe-eval` as a workaround for browser-extension console warnings.
- `microphone=(self)` is allowed for the voice feature. Camera and geolocation are denied.
- This patch does not change password hashing, JWT lifetime, database schema, or project ownership code. Your inspected project already scopes project queries by owner; keep that behavior.
- Security headers and rate limiting do not replace authentication, authorization, dependency updates, backups, monitoring, or a penetration test.

## Validation after deployment

- `GET /health` returns the expected health response.
- Registration and login still work from the production Vercel domain.
- Repeated login attempts eventually return HTTP 429 with `Retry-After`.
- API responses include `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, and `Strict-Transport-Security` on HTTPS.
- A request with a declared body larger than 1 MB returns HTTP 413.
- Confirm the production browser console has no CSP violations for resources your app actually needs.

Do not commit secrets, `.env` files, database URLs, JWT secrets, or provider API keys.
