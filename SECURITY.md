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

### Accounts and sessions

- Passwords hashed with bcrypt; minimum length 10.
- Sessions use short-lived JWT access cookies (15 min) and refresh cookies (7 days), `HttpOnly`, `SameSite=Lax`, `Secure` unless `COOKIE_SECURE=false`.
- State-changing browser requests require the `X-WebBorders-Client: web` header (CSRF defence in depth).
- Failed logins are throttled per client and email combination (lockout after repeated failures).
- Agent keys (`wbk_<prefix>_<secret>`) and webhook secrets are shown once. Agent keys are stored as SHA-256 hashes.
- Admin rights are granted only to the account configured in `ADMIN_EMAIL`. Open registration never creates admins.

### Privacy

- Volunteer IP addresses are not stored with measurements and never exposed. Rate limiting uses `HMAC-SHA256(IP_HASH_SECRET, ip)` with short-lived records.
- Public agent records omit owner, label, ASN and key material; timestamps are rounded to the hour.
- Email addresses are visible only to the account owner and the instance admin.
- Login-attempt and rate-limit records expire automatically; webhook delivery logs are kept for 30 days.

### Configuration

There are no default secrets. The backend refuses to start without `MONGO_URL`, `DB_NAME`, `JWT_SECRET` and `IP_HASH_SECRET`. Only set `TRUST_PROXY_HEADERS=true` when the backend is reachable exclusively through your reverse proxy.

## Out of scope

- Findings that require a compromised host running the agent or server.
- Rate-limit thresholds that are configurable by the operator.
- Missing security headers on static assets served by your own reverse proxy.
