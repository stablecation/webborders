# Architecture

## Overview

```
 volunteer agents ──HTTPS──▶ ┌─────────────────────────────┐ ◀── browsers (public, no login)
 (stdlib Python)  tasks/     │ FastAPI backend (/api)      │ ◀── API clients, RSS readers
                  measurements│  routers → ingestion →      │
 reference agent ─(in-proc)─▶│  validation → classification │──▶ signed webhooks
                             │  aggregation → alerts        │
                             └──────────────┬──────────────┘
                                            │ Motor (async)
                                       ┌────▼────┐
                                       │ MongoDB │
                                       └─────────┘
 React SPA (Tailwind, MapLibre) ── served as static files; talks only to /api
```

All HTTP routes live under `/api`. Public read endpoints are under `/api/v1`, agent endpoints under `/api/v1/agent`, contributor endpoints under `/api/v1/me`, moderation under `/api/v1/admin`, sessions under `/api/auth`.

## Backend modules (`backend/webborders/`)

| Module | Responsibility |
| --- | --- |
| `config.py` | Reads environment variables. Secrets have no defaults. |
| `database.py` | Motor client, index creation (including TTL indexes). |
| `models.py` | Pydantic models for documents and request bodies; `BaseDocument` maps `_id` ↔ `id`. |
| `adapters/` | `base.py` defines `ServiceAdapter` and `Target`; `registry.py` discovers every module in `adapters/services/`, validates it and syncs service records. |
| `routers/agent_api.py` | `GET /tasks` (approved targets for this agent) and `POST /measurements`. |
| `ingestion.py` | Runs validators, duplicate and frequency checks, classifies, stores, updates agent counters, triggers alert evaluation. |
| `validation.py` | Ordered list of `Validator` plugins. Each returns a rejection reason or `None`. |
| `classification.py` | Measurement → `ok` / `partial` / `failed` + stage + reason. |
| `aggregation.py` | MongoDB aggregation pipelines for current status, history buckets, failure breakdowns and exports. |
| `alerts.py` | Detects status transitions per service × country × vantage, stores public events, dispatches webhooks. |
| `exports/` | Export format plugins (`json`, `csv`). |
| `reference_agent.py` | Optional in-process agent that reuses the real agent package. Leader-locked so multiple workers do not double-measure. |
| `security.py`, `deps.py`, `rate_limit.py`, `net_safety.py` | Passwords, session tokens, agent keys, client-address resolution behind trusted proxies, IP hashing, auth dependencies, Mongo-backed rate limiting, SSRF-safe outbound HTTP. |
| `sessions.py` | Server-side sessions: creation, sliding and absolute expiry, revocation on logout. |
| `http_security.py` | Browser security headers for every backend response. |

## Data model (MongoDB collections)

| Collection | Key fields | Notes |
| --- | --- | --- |
| `users` | `email` (unique), `password_hash`, `role` (`contributor`/`admin`), `status` | Admin only from `ADMIN_EMAIL`. |
| `sessions` | `user_id`, `created_at`, `expires_at` (TTL), `revoked_at` | One per sign-in. Tokens are valid only while their session is. |
| `agents` | `public_id`, `owner_id`, `kind` (`volunteer`/`reference`), `country`, `network_type`, `vantage` (`community`/`datacenter`), `asn`, `key_prefix`, `key_hash`, `status`, `trust`, counters | Key stored as SHA-256 only. `asn` is private to the owner and admins. |
| `measurements` | `agent_id`, `client_measurement_id` (unique per agent), `service_slug`, `target_id`, `country`, `vantage`, `network_type`, `started_at`, `received_at`, `outcome`, `stage`, `reason`, `dns`/`tcp`/`tls`/`http` evidence, `flags`, `excluded` | No IP address or ASN of the submitter. |
| `services` | `slug`, `active`, `retired` | Mirrors adapters; admins can pause. |
| `status_snapshots` | `service_slug`, `country`, `vantage`, `status` | Last known status, used to detect transitions. |
| `alert_events` | `service_slug`, `country`, `vantage`, `from_status`, `to_status`, `confidence`, counts, `observation`, `disclaimer` | Public feed. |
| `webhooks`, `webhook_deliveries` | URL, filters, secret, failure counter; delivery log with 30-day TTL | |
| `ingest_stats` | per-day accepted/rejected/flag counters | Data-quality page. |
| `rate_limits`, `login_attempts` | TTL-expiring counters | Keys are hashed. |
| `locks` | leader lock for the reference agent | |
| `migrations` | markers of one-off data fixes that have run | |

## Measurement lifecycle

1. The agent calls `GET /api/v1/agent/tasks` with `Authorization: Bearer <key>` and receives approved targets, the interval and timeout.
2. For each target it runs DNS → TCP → TLS → HTTP, stopping at the first failure, and records timings and evidence (status code, body size and SHA-256, marker found, certificate issuer and expiry, redirect host).
3. It submits batches of up to 50 measurements to `POST /api/v1/agent/measurements`.
4. The server validates each measurement independently; rejected ones are returned with a reason and counted on the data-quality page.
5. Accepted measurements are classified and stored with the agent's declared country, network type and vantage.
6. Alert evaluation runs for every touched service × country × vantage.

## Status aggregation

For a window of `STATUS_WINDOW_HOURS` (default 6) per service × country × vantage:

- fewer than `MIN_SAMPLES_FOR_STATUS` (default 3) measurements → `insufficient_data`
- ≥ 90 % `ok` → `available`
- ≥ 80 % `failed` → `unreachable`
- otherwise → `partial`

Confidence is `corroborated` when at least `MIN_CORROBORATING_OWNERS` (default 2) distinct accounts contributed, otherwise `single_vantage`. The reference agent counts as the instance operator. Measurements from suspended agents are excluded.

## Frontend (`frontend/src/`)

- `pages/` – one file per route. Public pages work without login; `/account` and `/admin` are protected.
- `components/` – shared building blocks (status badges, vantage badges, map, charts, evidence table).
- `visualizations/registry.js` – dashboard widgets; adding a widget is one file plus one registry entry.
- `i18n/` – locale JSON files and a tiny translation provider.
- `lib/api.js` – axios client with cookie credentials, the `X-WebBorders-Client` header and transparent session refresh.

## Deployment

`docker-compose.yml` runs MongoDB, the backend (uvicorn) and the frontend (nginx serving the static build and proxying `/api` to the backend). An optional `agent` profile runs a volunteer agent next to the server. See [docs/SELF_HOSTING.md](docs/SELF_HOSTING.md).

## Extension points

Service adapters, validators, export formats, dashboard widgets and locales are plugin-style. See [docs/EXTENDING.md](docs/EXTENDING.md).
