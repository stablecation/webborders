# REST API reference

Base path: `/api`. Interactive OpenAPI documentation is served by every instance at `/api/docs` (Swagger UI) and `/api/redoc`; the schema is at `/api/openapi.json`.

All public endpoints are read-only, need no authentication and return JSON unless noted. Timestamps are ISO 8601 in UTC. Country codes are ISO 3166-1 alpha-2. `vantage` is `community` (residential, mobile, education, business and other networks) or `datacenter`.

Public `GET` requests are rate limited per client (`PUBLIC_API_RATE_LIMIT_PER_MINUTE`, default 300). Exceeding the limit returns `429` with `Retry-After`.

## Public endpoints (`/api/v1`)

| Method & path | Description | Query parameters |
| --- | --- | --- |
| `GET /health` | Instance health, version, methodology version, reference-agent state | – |
| `GET /stats` | Real totals: measurements, agents, countries, services, last measurement | – |
| `GET /services` | Service directory with current status per vantage | `q`, `category`, `kind` |
| `GET /services/{slug}` | Adapter definition, current status by country and vantage, failure breakdown | – |
| `GET /services/{slug}/history` | Time-bucketed history | `country`, `vantage`, `days` (1–90) |
| `GET /services/{slug}/measurements` | Recent individual measurements (evidence) | `country`, `vantage`, `limit` (≤ 100) |
| `GET /measurements/latest` | Latest measurements across services | `limit`, `vantage` |
| `GET /history` | History for any combination | `service`, `country`, `vantage`, `days` |
| `GET /map` | Per-country status for the map | `service`, `vantage` (default `community`) |
| `GET /compare` | Side-by-side history | `services` (required, ≤ 4, comma-separated), `countries` (required, ≤ 6), `vantage`, `days` (≤ 30) |
| `GET /targets` | Public list of approved targets (used by `webborders-agent check`) | – |
| `GET /countries` | Countries with measurement coverage | – |
| `GET /countries/{code}` | Per-service status in one country | – |
| `GET /coverage` | Agent coverage by country and network type (pseudonymous) | – |
| `GET /alerts` | Public alert feed | `service`, `country`, `limit` |
| `GET /alerts/rss` | Alert feed as RSS 2.0. Links use the operator's `PUBLIC_BASE_URL`; `503` if it is not configured | – |
| `GET /methodology` | Thresholds, validators and wording in machine-readable form | – |
| `GET /data-quality` | Accepted/rejected counts and rejection reasons per day | `days` |
| `GET /export/formats` | Available export formats | – |
| `GET /export` | Aggregate export | `format` (`json`, `csv`), `service`, `country`, `vantage`, `days` (1–90), `granularity` |
| `GET /docs`, `GET /docs/{name}` | Project documentation rendered on the site | – |
| `GET /contributor-tasks` | Proposed contributor tasks | – |
| `GET /downloads/agent.zip` | Agent source bundled with this instance | – |

Status values: `available`, `partial`, `unreachable`, `insufficient_data`. Confidence: `corroborated`, `single_vantage`.

### Example

```bash
curl -s "https://<server>/api/v1/services/wikipedia/history?country=DE&vantage=community&days=7"
```

```json
{
  "service": "wikipedia",
  "bucket": "day",
  "points": [
    {"bucket_start": "2026-01-01T00:00:00Z", "samples": 96, "ok": 95, "partial": 1, "failed": 0,
     "ok_ratio": 0.9896, "status": "available", "confidence": "corroborated", "median_total_ms": 212.4}
  ]
}
```

(Field names are illustrative of the shape; the OpenAPI schema on your instance is authoritative.)

## Agent endpoints (`/api/v1/agent`)

Authenticate with `Authorization: Bearer wbk_<prefix>_<secret>`.

### `GET /tasks`

```json
{
  "agent": {"public_id": "agt_…", "country": "DE", "network_type": "residential", "vantage": "community", "trust": "probation"},
  "interval_seconds": 900,
  "timeout_seconds": 10,
  "max_batch": 50,
  "targets": [{"service_slug": "wikipedia", "target_id": "portal", "url": "https://www.wikipedia.org/", "method": "GET",
               "expected_status": [200], "body_marker": "Wikipedia", "max_body_bytes": 262144, "allow_redirect_hosts": []}],
  "server_time": "2026-01-01T12:00:00Z"
}
```

### `POST /measurements`

Body (max 512 KiB, `Content-Length` required):

```json
{
  "agent_version": "0.1.0",
  "measurements": [{
    "client_measurement_id": "1b9d6bcd-bbfd-4b2d-9b5d-ab8dfbbd4bed",
    "service_slug": "wikipedia",
    "target_id": "portal",
    "started_at": "2026-01-01T12:00:00Z",
    "dns":  {"ok": true, "duration_ms": 12.1, "addresses": ["185.15.59.224"]},
    "tcp":  {"ok": true, "duration_ms": 20.3, "address": "185.15.59.224", "port": 443},
    "tls":  {"ok": true, "duration_ms": 35.0, "version": "TLSv1.3", "cipher": "TLS_AES_256_GCM_SHA384",
             "cert_subject": "*.wikipedia.org", "cert_issuer": "…", "cert_not_after": "2026-03-01T00:00:00Z"},
    "http": {"ok": true, "duration_ms": 80.2, "status_code": 200, "ttfb_ms": 70.0, "body_bytes": 65536,
             "body_truncated": false, "body_sha256": "…", "marker_found": true, "redirect_host": null, "redirects": []},
    "total_ms": 150.4
  }]
}
```

A failed phase carries `"ok": false` and an `error` code (for example `nxdomain`, `timeout`, `refused`, `reset`, `cert_invalid`, `hostname_mismatch`, `private_address`); later phases are omitted.

Response:

```json
{"accepted": 1, "rejected": [{"client_measurement_id": "…", "reason": "duplicate"}]}
```

Errors: `401` invalid key, `403` revoked or suspended agent, `413` body too large, `422` schema error, `429` hourly budget exceeded.

## Session endpoints (`/api/auth`)

Browser clients only. Cookie-based; every `POST` must send `X-WebBorders-Client: web` (otherwise `403`).

| Method & path | Behaviour |
| --- | --- |
| `POST /register` `{email, password}` | Always `202` with the same body, whether or not the address is already registered. Does not sign in; call `/login` next. |
| `POST /login` `{email, password}` | `200` and session cookies, or the same `401` for an unknown address and a wrong password. `429` after repeated failures. |
| `POST /logout` | Revokes the session on the server; its tokens are rejected from then on. |
| `POST /refresh` | New cookies for the same session while it is active. |
| `GET /me` | The signed-in account. |

Sessions end after 7 days without use and at most 30 days after sign-in.

## Contributor endpoints (`/api/v1/me`, signed in)

| Method & path | Description |
| --- | --- |
| `GET /agents` | Your agents (with private label, ASN, key hint) |
| `POST /agents` | `{label, country, network_type, asn?}` → returns the key once. The ASN stays private and is never published |
| `POST /agents/{public_id}/revoke` | Revoke immediately; accepted measurements stay in the dataset (admins suspend an agent to exclude them) |
| `GET /webhooks` | Your webhooks |
| `POST /webhooks` | `{url, description?, service_slugs[], countries[], vantages[]}` → returns the signing secret once |
| `DELETE /webhooks/{id}` | Delete |
| `POST /webhooks/{id}/test` | Send a signed test event |
| `GET /webhooks/{id}/deliveries` | Last deliveries (30-day retention) |

## Admin endpoints (`/api/v1/admin`, instance owner)

`GET /overview` · `GET /deployment-check` (how the caller's address was resolved from the proxy chain, plus configuration notes) · `GET /agents` · `POST /agents/{public_id}/suspend` `{reason}` · `POST /agents/{public_id}/reinstate` · `GET /services` · `POST /services/{slug}/active` `{active}`

## Webhook payload

```http
POST /your-endpoint
Content-Type: application/json
X-WebBorders-Event: availability_change
X-WebBorders-Delivery: 3f0c…
X-WebBorders-Timestamp: 1767268800
X-WebBorders-Signature: sha256=5d1c…
```

```json
{"type": "availability_change", "delivery_id": "3f0c…",
 "data": {"service_slug": "github", "country": "BR", "vantage": "community", "from_status": "available", "to_status": "partial",
          "confidence": "single_vantage", "samples": 12, "ok": 7, "partial": 4, "failed": 1, "agents": 2,
          "observation": "In the last 6h, 7 of 12 measurements …", "disclaimer": "Observation only. …"}}
```

Verify in Python:

```python
import hashlib, hmac, time

def verify(secret: str, timestamp: str, body: bytes, signature: str) -> bool:
    if abs(time.time() - int(timestamp)) > 300:
        return False
    expected = hmac.new(secret.encode(), timestamp.encode() + b"." + body, hashlib.sha256).hexdigest()
    return hmac.compare_digest("sha256=" + expected, signature)
```
