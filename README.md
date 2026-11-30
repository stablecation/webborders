# WebBorders

**One internet. Different experiences. Know the difference.**

WebBorders is an open-source, self-hostable platform that measures how websites, APIs and digital services behave from different countries and networks. Volunteers run a small, auditable monitoring agent; the server validates every measurement, aggregates them per service, country and network type, and publishes the results on a public dashboard, a world map and an open REST API.

WebBorders reports **observations, not explanations**. A failed connection can be an outage, a routing problem, a misconfiguration or deliberate interference, and from a single vantage point these look the same. The platform never labels a result as censorship or government blocking.

- Code licence: [Apache-2.0](LICENSE)
- Data licence for exports: CC-BY-4.0 by default (configurable with `DATA_LICENSE`)

## What it does

| Area | What you get |
| --- | --- |
| Monitoring agent | Python standard library only. DNS → TCP → TLS → HTTP checks of reviewed public endpoints, at most once every 5 minutes, with private-network and redirect protections. Docker image or `pip install`. |
| Ingestion | Authenticated, revocable agent keys; schema and consistency validation; duplicate detection; per-agent hourly budgets; probation for new agents. |
| Classification | Per measurement: `ok`, `partial` or `failed`, plus the failing stage and reason. Per service × country × network type: `available`, `partial`, `unreachable` or `insufficient_data`. |
| Public site | Dashboard, world map, service directory and detail pages, country pages, history, comparisons, coverage, alert feed, methodology, data quality, API docs, contributor area. No login needed to browse. |
| Exports and API | JSON and CSV aggregate exports, RSS alert feed, OpenAPI at `/api/docs`. |
| Alerts | Public alert feed plus signed (HMAC-SHA256) webhooks that contributors configure per service, country and network type. |
| Contributors | Email + password accounts, up to 3 agent keys each, agent and webhook management, moderation tools for the instance owner. |

### Honest by design

- **No invented data.** Countries without enough recent measurements show *insufficient data*. Nothing is filled in, interpolated or simulated.
- **Datacenter ≠ country.** Measurements from cloud or VPS agents (including the built-in reference agent) are shown in a separate *datacenter* layer and never presented as what people in that country experience.
- **Corroboration is visible.** A status is marked *corroborated* only when agents from at least two different contributors agree; otherwise it is labelled *single vantage*.
- **Volunteer privacy.** Volunteer IP addresses are never stored in measurements or shown anywhere. Rate limiting uses a keyed hash. Public agent records are pseudonymous and their timestamps rounded to the hour.

## How WebBorders differs from OONI and RIPE Atlas

| | OONI | RIPE Atlas | WebBorders |
| --- | --- | --- | --- |
| Primary question | Is there network interference or censorship? | How does Internet infrastructure (routing, DNS, latency) behave? | Do specific everyday services work for people in this country and network type, right now? |
| Unit of measurement | URL test lists, protocol-specific nettests | Pings, traceroutes, DNS, TLS to arbitrary targets | Reviewed *service adapters* (one small Python file per service) with stage-by-stage evidence |
| Interpretation | Anomaly and confirmed-blocking detection | Raw infrastructure data | Availability status only, with explicit "observation, not explanation" framing |
| Deployment | Central project with mobile/desktop probes | Hardware/software probes, credit system | Anyone can self-host the whole platform with Docker Compose |

WebBorders complements these projects. Where a status change needs explaining, OONI's interference research and RIPE Atlas' infrastructure data are the right next step (see [ROADMAP.md](ROADMAP.md) for planned links).

## Quick start (Docker Compose)

Requirements: Docker 24+ with the Compose plugin.

```bash
git clone https://github.com/stablecation/webborders.git && cd webborders
cp env.example .env
# Edit .env: set JWT_SECRET, IP_HASH_SECRET, ADMIN_EMAIL and ADMIN_PASSWORD.
#   openssl rand -hex 32   # run twice, once for each secret
docker compose up -d --build
```

Open http://localhost:8080. The owner account is created from `ADMIN_EMAIL` / `ADMIN_PASSWORD` on first start. The built-in reference agent (datacenter layer) starts measuring within a minute if `REFERENCE_AGENT_ENABLED=true`.

Run a volunteer agent against your own instance:

```bash
# 1. Sign in, open "My agents", create a key.
# 2. Put it in .env as WEBBORDERS_AGENT_KEY=..., then:
docker compose --profile agent up -d agent
```

See [docs/SELF_HOSTING.md](docs/SELF_HOSTING.md) for TLS, backups, upgrades and every configuration option, and [DEPLOYMENT.md](DEPLOYMENT.md) for Render + MongoDB Atlas.

## Local development

```bash
# MongoDB
docker run -d --name wb-mongo -p 27017:27017 mongo:7

# Backend (Python 3.11+)
cd backend
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.dev.txt
cp env.example .env        # then edit secrets
uvicorn server:app --reload --port 8001

# Frontend (Node 22+, yarn)
cd frontend
node scripts/standalone.js  # removes hosting-specific scripts; see docs/SELF_HOSTING.md
yarn install
cp env.example .env        # REACT_APP_BACKEND_URL=http://localhost:8001
yarn start

# Agent (Python 3.9+, no dependencies)
cd agent
pip install -e .[test]
webborders-agent check --server http://localhost:8001 --allow-insecure-server
```

### Tests

```bash
cd backend && pytest                       # API, ingestion, validation, adapters, security regressions (needs MongoDB)
# Optional end-to-end suite against a running instance (creates TEST_ accounts there):
E2E_BASE_URL=http://localhost:8080 E2E_ADMIN_EMAIL=... E2E_ADMIN_PASSWORD=... pytest tests/e2e
cd agent && pytest                         # safety, checks, runner, CLI
cd frontend && CI=true yarn test --watchAll=false
python scripts/render_contributor_tasks.py --check
python scripts/check_secrets.py            # no credentials or private .env files in the repository
```

All of these run in GitHub Actions on every pull request ([.github/workflows/ci.yml](.github/workflows/ci.yml)).

## Repository layout

```
agent/            Volunteer monitoring agent (stdlib-only Python package + Dockerfile)
backend/          FastAPI application
  webborders/
    adapters/     Service adapter contract, registry and one file per service
    exports/      Export format plugins (JSON, CSV)
    routers/      HTTP API (public, agent, account, admin, auth)
    validation.py Pluggable validators for untrusted measurements
    aggregation.py, classification.py, ingestion.py, alerts.py, reference_agent.py
  tests/
frontend/         React + Tailwind + MapLibre single-page app
  src/visualizations/  Dashboard widget registry
  src/i18n/            Locale files
docs/             Methodology, API, agent, adapters, self-hosting, extension points, contributor tasks
.github/          Issue/PR templates and CI
docker-compose.yml
```

Architecture details: [ARCHITECTURE.md](ARCHITECTURE.md).

## Contributing

New service adapters are the easiest way in: one file, no framework knowledge needed. Start with [CONTRIBUTING.md](CONTRIBUTING.md), [docs/ADAPTERS.md](docs/ADAPTERS.md) and the list of [proposed contributor tasks](docs/CONTRIBUTOR_TASKS.md). Please read the [code of conduct](CODE_OF_CONDUCT.md) and report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).

## Third-party data

- Country boundaries: [Natural Earth v5.1.2](https://github.com/nvkelso/natural-earth-vector/tree/v5.1.2) (public domain), 1:10m admin-0 countries and disputed boundaries. The default India-viewpoint map shows India’s claimed outline, while the current-administration option shows Natural Earth’s de facto boundaries. See [map methodology](docs/METHODOLOGY.md#map-boundaries).
- Map rendering: [MapLibre GL JS](https://maplibre.org/) (BSD-3-Clause).
- The agent can optionally ask Cloudflare's public `/cdn-cgi/trace` endpoint which country it appears to be in (`webborders-agent detect-country`); nothing is sent to Cloudflare beyond that request.
