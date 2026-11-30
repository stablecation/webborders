# Security Policy

## Reporting a vulnerability

Please **do not** open a public issue. Report vulnerabilities privately via GitHub's "Report a vulnerability" button on the repository's Security tab, or by email to **[SECURITY CONTACT EMAIL]**. Include steps to reproduce, the affected version or commit, and the impact you expect.

We aim to acknowledge reports within 3 working days and to agree on a disclosure timeline with you. We credit reporters who wish to be credited.

## Supported versions

Security fixes are made on the `main` branch and the latest release.

## Threat model

WebBorders accepts data from anonymous volunteers on the open internet and makes outbound requests on behalf of users (webhooks). The main risks and their mitigations:

### Untrusted measurements

| Risk | Mitigation |
| --- | --- |
| Forged or poisoned results | Every agent authenticates with its own revocable key. Measurements are validated against the reviewed adapter registry, the timestamp window, phase ordering, duration plausibility and HTTP evidence (`backend/webborders/validation.py`). |
| Replay / flooding | `client_measurement_id` is unique per agent; each target may be measured at most once per half interval; each agent has an hourly budget (`AGENT_MAX_MEASUREMENTS_PER_HOUR`); request bodies are limited to 512 KiB. |
| Sybil agents | Each account may hold at most `MAX_AGENTS_PER_USER` active agents; registrations are limited per client per hour; new agents start in *probation*; "corroborated" requires agreement from at least `MIN_CORROBORATING_OWNERS` distinct accounts. |
| Bad actors | Instance admins can suspend an agent, which excludes all of its measurements from aggregates until reinstated. Owners can revoke keys at any time. |

### Agent safety

The agent only measures targets the server provides from reviewed adapters. It re-checks each target locally (`agent/webborders_agent/safety.py`): HTTPS on port 443, public DNS names only, no IP literals, GET or HEAD only, no credentials in URLs, redirects reported but never followed to hosts outside the allow-list, DNS answers in private, loopback, link-local or reserved ranges are refused, response bodies are capped. The minimum interval is 5 minutes. The agent needs no privileges and runs as an unprivileged user in Docker.

### Server-side request forgery (webhooks)

Webhook URLs must be HTTPS (unless `ALLOW_HTTP_WEBHOOKS=true` for development) and are resolved before every delivery; any private, loopback, link-local, multicast or reserved address is refused, and the connection is pinned to the validated address so DNS rebinding cannot redirect it. Redirects are not followed. Delivery timeout is 5 seconds. A webhook is disabled after 10 consecutive failures.

Each delivery is signed: `X-WebBorders-Signature: sha256=HMAC_SHA256(secret, timestamp + "." + body)` with `X-WebBorders-Timestamp`. Receivers should reject timestamps older than five minutes.

### Client addresses and reverse proxies

Rate limits, registration limits and login throttling are keyed by the client address, so a client must not be able to choose that address.

- `X-Forwarded-For` is read **only** when the TCP connection comes from an address listed in `TRUSTED_PROXIES` (IP addresses or CIDR ranges). The default is empty: forwarded headers are ignored.
- The client is the entry written by the outermost trusted proxy, `TRUSTED_PROXY_HOPS` positions from the right. Entries further left are client-supplied and are never used.
- If the header is missing, shorter than `TRUSTED_PROXY_HOPS` or contains anything that is not an IP address, the backend falls back to the connecting address. It never falls back to the leftmost entry.
- `X-Real-IP`, `Forwarded`, `X-Forwarded-Host` and `X-Forwarded-Proto` are not used for any decision.
- If the ASGI server has already replaced the connecting address from forwarded headers (uvicorn does this for loopback peers unless it is started with `--no-proxy-headers`), the real peer can no longer be checked. WebBorders then believes neither the replaced address nor the header: such requests share one rate-limit identity that a client cannot choose, and a warning is logged. The bundled image starts uvicorn with `--no-proxy-headers`.
- The configuration is validated at start-up. Ranges broader than `/8` (IPv4) or `/16` (IPv6), such as `0.0.0.0/0`, are refused.
- **Admin → Deployment** shows how the current request was resolved and sends a request with a forged `X-Forwarded-For` header to confirm it is ignored. `tests/e2e/test_security_e2e.py` runs the same check against a deployed instance.

Setting `TRUSTED_PROXY_HOPS` higher than the number of proxies that really append to the header would let clients forge their address. The deployment check detects this.

### Accounts and sessions

- Passwords hashed with bcrypt; minimum length 10.
- Sessions are stored on the server (`sessions` collection). The access cookie (15 min) and refresh cookie carry a signed token that names the session; every authenticated request checks that the session exists, has not expired and has not been revoked.
- **Logging out revokes the session on the server.** Copies of its access or refresh token stop working immediately. Other sessions of the same account are not affected.
- A session expires after 7 days without use and at most 30 days after sign-in. Expired sessions are purged automatically.
- Cookies are `HttpOnly`, `SameSite=Lax` and `Secure` unless `COOKIE_SECURE=false`.
- State-changing browser requests, including logout and token refresh, require the `X-WebBorders-Client: web` header (CSRF defence in depth).
- Failed logins are throttled per client and email combination (lockout after repeated failures), whether or not the account exists.
- Agent keys (`wbk_<prefix>_<secret>`) and webhook secrets are shown once. Agent keys are stored as SHA-256 hashes.
- Admin rights are granted only to the account configured in `ADMIN_EMAIL`. Open registration never creates admins.

### Account enumeration

- `POST /api/auth/register` returns the same `202` response whether the address is new or already registered, never signs in and never changes an existing account. Both paths do the same password hashing work.
- `POST /api/auth/login` returns the same `401` response for an unknown address and for a wrong password, and performs a password check in both cases.

**Limitation.** WebBorders does not verify email ownership. Someone who registers an address and then tries to sign in with the password they chose can still infer whether the address was registered before. Registration limits (`REGISTRATIONS_PER_IP_PER_HOUR`) and login throttling slow this down but do not remove it. Closing it completely needs email verification, which requires an outbound mail service (see [ROADMAP.md](ROADMAP.md)).

### Browser security headers

| Header | API responses (backend) | Pages and static files (bundled nginx) |
| --- | --- | --- |
| `Content-Security-Policy` | `default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'` | `default-src 'self'; script-src 'self'; …; frame-ancestors 'none'` (see `frontend/nginx-security-headers.conf`) |
| `Strict-Transport-Security` | When `COOKIE_SECURE=true` (`HSTS_MAX_AGE`, `HSTS_INCLUDE_SUBDOMAINS`) | When the TLS proxy in front reports `X-Forwarded-Proto: https` |
| `X-Content-Type-Options: nosniff` | Yes | Yes |
| `Referrer-Policy: no-referrer` | Yes | Yes (also as a `<meta>` tag in the page) |
| `X-Frame-Options: DENY` | Yes | Yes |

Production builds of the frontend also embed the Content-Security-Policy as a `<meta>` tag (`frontend/plugins/csp/csp-html-plugin.js`), so the page is protected on hosts whose response headers you do not control. Scripts are allowed from the site itself only; inline scripts are allowed by hash, never with `'unsafe-inline'` or `'unsafe-eval'`. MapLibre needs `worker-src blob:` and `img-src data: blob:`, which the policy grants. Styles allow `'unsafe-inline'` because the UI libraries inject style elements.

The interactive API documentation (`/api/docs`, `/api/redoc`) loads Swagger UI and ReDoc from `cdn.jsdelivr.net` and therefore has its own, wider policy.

A `<meta>` tag cannot express `frame-ancestors`, HSTS or `nosniff`. If you serve the frontend without the bundled nginx, add those headers at your web server or CDN.

### Request limits

Every request body is capped at 1 MiB, counted as it is read, so a missing or false `Content-Length` does not bypass the limit. Measurement submissions must declare `Content-Length` and stay under 512 KiB. Public `GET` endpoints are rate limited per client (`PUBLIC_API_RATE_LIMIT_PER_MINUTE`).

### Privacy

- Volunteer IP addresses are not stored with measurements and never exposed. Rate limiting uses `HMAC-SHA256(IP_HASH_SECRET, ip)` with short-lived records.
- Public agent records omit owner, label, ASN and key material; timestamps are rounded to the hour.
- An agent's optional ASN is visible only to its owner and the instance admin. It is not copied into measurements and does not appear in public measurement records or exports. Measurements written by earlier versions carried a copy; the backend removes that field once at start-up.
- Email addresses are visible only to the account owner and the instance admin.
- Login-attempt, session and rate-limit records expire automatically; webhook delivery logs are kept for 30 days.

### Absolute links

Links in the RSS feed are built from `PUBLIC_BASE_URL`, which is validated at start-up (an `http(s)` origin without path, query or credentials). The `Host`, `X-Forwarded-Host` and `X-Forwarded-Proto` request headers are never used. Without `PUBLIC_BASE_URL` the feed answers `503`.

### Configuration and secrets

There are no default secrets. The backend refuses to start without `MONGO_URL`, `DB_NAME`, `JWT_SECRET` and `IP_HASH_SECRET`, or with an invalid `TRUSTED_PROXIES`, `TRUSTED_PROXY_HOPS` or `PUBLIC_BASE_URL`.

Never commit `.env` files, keys or credentials. `python scripts/check_secrets.py` scans the repository for private environment files, private keys, agent keys, webhook secrets, tokens and secrets with literal values; it runs in CI and in the backend test suite. If a secret was ever committed or shared, rotate it: changing `JWT_SECRET` signs out every session.

## Deployment checklist

Run these against the real deployment, because they depend on your proxies and domain:

1. Sign in as the owner and open **Admin → Deployment**. The resolved address must be your own public IP, and the forged-header test must pass.
2. `PUBLIC_BASE_URL` and `CORS_ORIGINS` are the exact public origin; the RSS feed links point to it.
3. `curl -sI https://your.domain/` shows `Content-Security-Policy`, `Strict-Transport-Security`, `X-Content-Type-Options`, `Referrer-Policy` and `X-Frame-Options`; the browser console shows no Content-Security-Policy violations on the map and dashboard.
4. Log in, copy the `access_token` cookie, log out, and confirm that `curl -H "Authorization: Bearer <token>" https://your.domain/api/auth/me` returns `401`.
5. `E2E_BASE_URL=https://your.domain E2E_ADMIN_EMAIL=... E2E_ADMIN_PASSWORD=... pytest tests/e2e/test_security_e2e.py -n 0` passes.

## Out of scope

- Findings that require a compromised host running the agent or server.
- Rate-limit thresholds that are configurable by the operator.
- Security headers removed or replaced by your own reverse proxy or CDN.
