# Self-hosting

WebBorders runs anywhere Docker runs. It has no external service dependencies beyond the public targets it measures.

## Requirements

- Docker 24+ with the Compose plugin
- 1 vCPU, 1 GB RAM and a few GB of disk are enough for a small instance
- A domain name and a TLS-terminating reverse proxy for public deployments

## Install

```bash
git clone https://github.com/stablecation/webborders.git && cd webborders
cp env.example .env
openssl rand -hex 32   # use for JWT_SECRET
openssl rand -hex 32   # use for IP_HASH_SECRET
$EDITOR .env           # set secrets, ADMIN_EMAIL, ADMIN_PASSWORD, PUBLIC_URL
docker compose up -d --build
docker compose ps
```

The site is served on `http://localhost:${HTTP_PORT:-8080}`. MongoDB and the backend are not published on the host. The stack uses its own network (`NETWORK_SUBNET`, default `172.28.0.0/24`); change it in `.env` if Docker reports that the address pool overlaps with another network.

### Public deployment behind TLS

Put a reverse proxy (Caddy, Traefik, nginx) in front of the `frontend` container, set `PUBLIC_URL=https://your.domain`, set `COOKIE_SECURE=true` and `TRUSTED_PROXY_HOPS=2`, and rebuild the frontend (`docker compose build frontend`) because the URL is baked into the static build. Example Caddyfile:

```
your.domain {
  reverse_proxy 127.0.0.1:8080
}
```

`PUBLIC_URL` must be the exact origin visitors use. Compose passes it to the backend as `CORS_ORIGINS` and `PUBLIC_BASE_URL` (used for links in the RSS feed; request `Host` headers are never trusted).

### Reverse proxies and client addresses

Rate limits are per visitor address, so the backend must learn that address from your proxies without letting visitors forge it.

| Variable | Meaning |
| --- | --- |
| `TRUSTED_PROXIES` | IP addresses or CIDR ranges of the proxies that connect to the backend directly. `X-Forwarded-For` is ignored for connections from anywhere else. Empty means: never trust it. |
| `TRUSTED_PROXY_HOPS` | How many proxies append an entry to `X-Forwarded-For` before the request reaches the backend. The visitor is the entry that many positions from the right. |

With Docker Compose, `TRUSTED_PROXIES` is set for you to the fixed address of the bundled nginx (`PROXY_ADDRESS`, default `172.28.0.250` on `NETWORK_SUBNET`). You only choose the hop count:

| Topology | `TRUSTED_PROXY_HOPS` |
| --- | --- |
| Browser → bundled nginx → backend | `1` |
| Browser → Caddy/Traefik/nginx with TLS → bundled nginx → backend | `2` |
| Browser → CDN → TLS proxy → bundled nginx → backend | `3` |

Each proxy must **append** to `X-Forwarded-For` (the default for nginx, Caddy, Traefik and the common CDNs). If the header is shorter than the hop count or malformed, the backend falls back to the connecting address, which is safe but puts all visitors in one rate-limit bucket. A hop count that is too high is unsafe, because visitors could then forge their address.

Without Compose, run uvicorn with `--no-proxy-headers` (as `backend/Dockerfile` does) so that only WebBorders interprets forwarded headers, and set `TRUSTED_PROXIES` to your proxy's address (for a proxy on the same host: `127.0.0.1`). By default uvicorn rewrites the address of loopback connections itself, before WebBorders can check them. WebBorders does not believe a rewritten address: those requests share one rate-limit identity until you add the flag, and the deployment check reports it.

**Verify it:** sign in as the owner and open **Admin → Deployment**. It shows the address your request was attributed to (it must be your own public IP, not a proxy's) and tests that a forged `X-Forwarded-For` header is ignored.

### Security headers

The bundled nginx sends `Content-Security-Policy`, `X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options` and `Permissions-Policy` for pages and static files (`frontend/nginx-security-headers.conf`); the backend sends its own for API responses. `Strict-Transport-Security` is sent by nginx when your TLS proxy forwards `X-Forwarded-Proto: https`, and by the backend when `COOKIE_SECURE=true`.

If you change what the page loads (self-hosted fonts, an analytics script, an API on another origin), update the policy in `frontend/nginx-security-headers.conf`; `frontend/src/__tests__/securityHeaders.test.js` keeps it in step with the policy embedded in the build. See [SECURITY.md](../SECURITY.md) for the deployment checklist.

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `MONGO_URL` | – (required) | MongoDB connection string |
| `DB_NAME` | – (required) | Database name |
| `JWT_SECRET` | – (required) | Session signing secret |
| `IP_HASH_SECRET` | – (required) | Key for hashing client IPs used in rate limits |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | empty | Owner account created on start-up if it does not exist yet (an existing account is never overwritten) |
| `CORS_ORIGINS` | empty | Comma-separated allowed origins (only needed if the API is on a different origin) |
| `PUBLIC_BASE_URL` | empty | Public origin of the site, e.g. `https://your.domain`. Used for absolute links in the RSS feed, which is disabled without it |
| `COOKIE_SECURE` | `true` | Set `false` only for plain-HTTP local use |
| `TRUSTED_PROXIES`, `TRUSTED_PROXY_HOPS` | empty, `1` | See "Reverse proxies and client addresses" |
| `HSTS_MAX_AGE` | `31536000` when `COOKIE_SECURE=true`, else `0` | `Strict-Transport-Security` lifetime in seconds; `0` disables it |
| `HSTS_INCLUDE_SUBDOMAINS` | `false` | Add `includeSubDomains` (only if every subdomain is served over HTTPS) |
| `REFERENCE_AGENT_ENABLED` | `false` | Run the built-in datacenter reference agent |
| `REFERENCE_AGENT_INTERVAL_SECONDS` | `900` | Minimum 300 |
| `REFERENCE_AGENT_COUNTRY` | `auto` | ISO code, or `auto` to ask Cloudflare's trace endpoint |
| `REFERENCE_AGENT_LABEL` | `Datacenter reference agent` | |
| `STATUS_WINDOW_HOURS` | `6` | Aggregation window |
| `MIN_SAMPLES_FOR_STATUS` | `3` | Below this: insufficient data |
| `MIN_CORROBORATING_OWNERS` | `2` | Distinct accounts for "corroborated" |
| `SLOW_RESPONSE_THRESHOLD_MS` | `5000` | Above this: partial (slow) |
| `AGENT_INTERVAL_SECONDS` | `900` | Interval sent to agents (minimum 300) |
| `AGENT_TIMEOUT_SECONDS` | `10` | Per-stage timeout sent to agents |
| `AGENT_MAX_MEASUREMENTS_PER_HOUR` | `120` | Hourly budget per agent |
| `MAX_AGENTS_PER_USER` | `3` | Active agents per account |
| `MAX_WEBHOOKS_PER_USER` | `5` | Webhooks per account |
| `REGISTRATIONS_PER_IP_PER_HOUR` | `5` | Account sign-ups per client per hour |
| `PUBLIC_API_RATE_LIMIT_PER_MINUTE` | `300` | Public GET requests per client per minute |
| `ALLOW_HTTP_WEBHOOKS` | `false` | Allow `http://` webhook URLs (development only) |
| `DATA_LICENSE` | `CC-BY-4.0` | Licence stated in exports |
| `DOCS_ROOT` | repository root | Where documentation and the agent source are read from |

Frontend build arguments: `REACT_APP_BACKEND_URL` (public origin of the site, e.g. `https://your.domain`) and optional `REACT_APP_REPOSITORY_URL` (shown as GitHub links once it no longer contains `YOUR-ORG`).

## Running an agent next to the server

```bash
# create a key under "My agents", add WEBBORDERS_AGENT_KEY=... to .env
docker compose --profile agent up -d agent
```

The compose agent talks to the backend over the internal network. Declare the network type of the host you run it on (usually *datacenter*).

## Backups

```bash
docker compose exec mongo mongodump --archive --db "$DB_NAME" > webborders-$(date +%F).archive
# restore
docker compose exec -T mongo mongorestore --archive --nsInclude "$DB_NAME.*" < webborders-YYYY-MM-DD.archive
```

## Upgrades

```bash
git pull
docker compose up -d --build
```

Indexes are created at start-up. Adapters are synchronised from the code on every start.

## Hosting-specific files

The repository was bootstrapped in a hosted development environment that injects a preview script, an analytics snippet and two development-only packages into the frontend. They are not used by WebBorders. `frontend/scripts/standalone.js` removes them; the frontend Dockerfile and CI run it automatically. Run it once yourself before local frontend development:

```bash
cd frontend && node scripts/standalone.js
```

The interface loads the IBM Plex Sans, Plus Jakarta Sans and JetBrains Mono fonts from Google Fonts. To avoid third-party requests, self-host the fonts and update `public/index.html`.
