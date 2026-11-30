# WebBorders – Product Requirements

## Original problem statement (user's words, condensed only where repeated)
Build a production-quality, open-source platform called **WebBorders** – decentralized, community-powered internet availability intelligence ("One internet. Different experiences. Know the difference."). Start by inspecting the environment; produce architecture, database schema, API contracts, security model, repository structure and milestones; research OONI and RIPE Atlas and differentiate meaningfully; build incrementally with tests. Requested features: global map, service directory/details, volunteer monitoring agent with DNS/TCP/TLS/HTTP checks, status classification, histories, public API, modular service adapters, alerts, contributor dashboard, JSON/CSV exports, comparisons, methodology and data-quality pages, premium responsive dark-navy UI with optional light mode. Safe, non-invasive monitoring; authenticated submissions; rate limits; validation; duplicate detection; SSRF protection; never expose volunteer IPs; never call a failed test censorship. Apache-2.0, README, CONTRIBUTING, CODE_OF_CONDUCT, SECURITY, ARCHITECTURE, ROADMAP, GitHub templates, CI, contributor docs, at least 25 contributor tasks with acceptance criteria. MVP: working agent, ingestion backend, timestamped storage, ten service adapters, dashboard/map/history, Docker local install, tests, contributor docs.

### User choices
- Volunteers: instant self-registration with strict limits
- Sign-in: email and password
- Alerts: public on-site alert feed + webhook to a user-chosen URL
- Preview before volunteers: one reference agent on this server
- Accept the React + FastAPI + MongoDB stack (instead of Next.js/PostgreSQL)
- Fully independent open-source project runnable outside Emergent; exportable to GitHub under Apache-2.0
- Public dashboard/map/services/API without sign-in; revocable agent keys; untrusted measurements validated
- Never show fake statistics, nodes, contributors or results; separate datacenter from countrywide data
- Dedicated Contribute page with GitHub links, agent install instructions, contribution guides; 25+ tasks
- Don't implement every optional extension; secure APIs/auth/agents/webhooks; no hardcoded production credentials
- Every button/page must work; build and test the complete MVP before declaring finished

## Architecture
- Backend: FastAPI (`/app/backend/server.py`, package `webborders/`), MongoDB via Motor. Routers: auth, services, insights, exports, agent_api, account, admin. Modules: adapters (registry + 10 services), validation (pluggable validators), ingestion, classification, aggregation, alerts (feed + HMAC-signed webhooks, SSRF-safe), exports (json/csv), reference_agent (in-process, leader-locked), rate_limit, net_safety, security.
- Agent: `/app/agent` stdlib-only Python package + Dockerfile (`run`, `check`, `detect-country`), local safety checks.
- Frontend: React + Tailwind + shadcn + MapLibre (`/app/frontend/src`), pages: Landing, Dashboard, Map, Services, ServiceDetail, Countries, CountryDetail, History, Compare, Contribute, Coverage, Alerts, Developers (API docs, route `/developers` because ingress sends `/api*` to backend), Methodology, Roadmap, Docs, Login/Register, Account (agents + webhooks), Admin, 404.
- Repo/OSS: LICENSE (Apache-2.0), README, CONTRIBUTING, CODE_OF_CONDUCT, SECURITY, ARCHITECTURE, ROADMAP, docs/ (ADAPTERS, AGENT, API, METHODOLOGY, SELF_HOSTING, EXTENDING, CONTRIBUTOR_TASKS + contributor-tasks.json with 30 tasks), scripts/render_contributor_tasks.py, .github (issue templates, PR template, CI workflow), docker-compose.yml, backend/Dockerfile, frontend/Dockerfile + nginx.conf, frontend/scripts/standalone.js (strips hosting-only scripts/packages for standalone builds), .env.example files.

## Implemented (2026-11-30)
- Full MVP backend, agent, frontend, docs, Docker Compose, CI as above
- Fixes after testing: map container height bug; `/api-docs` → `/developers`; mobile menu closes on navigation; mobile overflow on compare/country/coverage/docs; dashboard Community/Datacenter labels; webhook delete confirmation; agent-cap check before quota + race-safe compensation; async DNS in webhook validation; explicit CORS origin; logout from protected page lands on `/`
- E2E suites (backend/tests/e2e) read E2E_BASE_URL / E2E_ADMIN_EMAIL / E2E_ADMIN_PASSWORD from env (skipped otherwise)
- Tests: backend unit 41 pass; agent 40 pass; frontend jest 9 pass; testing agent iteration 1 (45/45 e2e) and iteration 2 (all retests pass)

## Security hardening after audit (2026-11-30)
- Trusted proxies: `TRUSTED_PROXIES` (IPs/CIDRs, validated, broad ranges refused) + `TRUSTED_PROXY_HOPS`; `X-Forwarded-For` only believed from a trusted peer, otherwise the connecting address; an address rewritten by the ASGI server is never believed (shared `unverified` identity); Admin → Deployment tab + `GET /api/v1/admin/deployment-check` verify the topology. Preview chain: Cloudflare → Google LB → ingress → pod (`10.0.0.0/8`, hops 3)
- Server-side sessions (`sessions` collection): tokens carry `sid`; logout revokes immediately; 7-day sliding / 30-day absolute expiry; logout and refresh require `X-WebBorders-Client: web`
- No account enumeration: register always `202` with one generic body and never signs in (UI goes to `/login` with a neutral notice); login failures identical
- Headers: API responses get CSP/HSTS/nosniff/Referrer-Policy/X-Frame-Options from `http_security.py`; bundled nginx sets them for pages; production builds embed a CSP `<meta>` (inline scripts by hash)
- 1 MiB request-body cap counted while reading (`BodySizeLimitMiddleware`)
- ASN only on the agent record (owner/admin); not in measurements, public endpoints or exports; one-off start-up migration strips the legacy field
- RSS links only from validated `PUBLIC_BASE_URL` (503 when unset)
- `scripts/check_secrets.py` + `tests/test_repo_hygiene.py` in CI
- Tests: backend 111 pass (65 opt-in e2e skipped locally), e2e against preview 65/65, agent 40, frontend jest 18; testing agent iteration 3; second security audit: PASS

## Known notes
- Open decisions for the owner: add an `.env` rule to `.gitignore` (left untouched: empty since the platform baseline, hosting may rely on it); remove unused `python-jose`/`passlib`/`python-multipart` from the hosting template `backend/requirements.txt`
- Before/after publishing: set `PUBLIC_BASE_URL` and `CORS_ORIGINS` to the production origin; re-check `TRUSTED_PROXY_HOPS` on Admin → Deployment; page-level headers (frame protection) depend on the host when the bundled nginx is not used; confirm `.env.example` files and `frontend/yarn.lock` reach the public repository (untracked in the workspace git)
- Residual: no email-ownership verification, so register-then-login can still reveal whether an address existed (documented in SECURITY.md)
- `backend/.env` holds the admin password and secrets – keep it out of any public repository (use .env.example)
- Placeholders to replace before publishing: `YOUR-ORG` repository URL (REACT_APP_REPOSITORY_URL / REPOSITORY_URL / .github config), `[SECURITY CONTACT EMAIL]` in SECURITY.md, `[CONDUCT CONTACT EMAIL]` in CODE_OF_CONDUCT.md
- Docker images and GitHub Actions workflow were written but not executed in this environment (no Docker daemon)

## Backlog
- P1: email ownership verification for new accounts (needs an outbound mail service); Playwright E2E in CI (WB-011); offline GeoIP verification (WB-017); webhook retries (WB-022)
- P2: translations + language switcher (WB-005/006); sparklines (WB-008); shareable URLs (WB-009); retention roll-ups (WB-021); Helm chart (WB-029)
- Full list: docs/CONTRIBUTOR_TASKS.md
