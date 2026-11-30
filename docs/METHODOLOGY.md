# Methodology

This document explains exactly what WebBorders measures, how results are validated and aggregated, and what conclusions they do and do not support. The live values used by an instance are published at `/api/v1/methodology` and on the site's Methodology page.

## What is measured

Each measurement is one attempt by one agent to reach one reviewed target, in four stages that stop at the first failure:

1. **DNS** – resolve the target host with the agent's system resolver. Answers in private or reserved ranges are treated as a failure (`private_address`) and the agent goes no further.
2. **TCP** – connect to the first public address on port 443.
3. **TLS** – handshake with certificate and hostname verification using the system trust store.
4. **HTTP** – send one GET or HEAD request, read at most the adapter's byte limit, record status, timing, body size and hash, and whether the expected marker text is present. Redirects are recorded, not followed.

## Per-measurement outcome

| Outcome | Meaning |
| --- | --- |
| `ok` | All stages succeeded, the status code was expected, the marker (if any) was found, and total time was below the slow threshold (default 5 s). |
| `partial` | Connected, but the response was unexpected (status code, missing marker) or slow. |
| `failed` | A stage failed. The failing stage and an error code are recorded. |

## Validation of untrusted data

Measurements come from volunteers and are untrusted. Before acceptance, each one must pass, in order:

1. **approved_target** – service and target exist in the reviewed registry and are enabled.
2. **timestamp_window** – not more than 5 minutes in the future, not older than 24 hours.
3. **phase_consistency** – stages appear in order and stop after the first failure; a failed stage has an error code; a successful DNS stage has addresses.
4. **duration_bounds** – timings are plausible for the configured timeout and consistent with the total.
5. **http_evidence** – a successful HTTP stage reports a status code.
6. **duplicate** – the same `client_measurement_id` is accepted once per agent.
7. **too_frequent** – at most one measurement per target per half scheduling interval.
8. **rate_limit** – each agent has an hourly budget.

Rejected measurements are counted by reason on the Data quality page. Non-rejecting observations are attached as **flags** (for example `dns_private_answer`, `tls_certificate_problem`, `redirect_not_followed`, `body_truncated`).

Validation can show that a measurement is well-formed and plausible; it cannot prove that an agent is honest. That is why confidence and vantage are always shown.

## Aggregated status

For each service × country × vantage, over the last `STATUS_WINDOW_HOURS` (default 6):

| Status | Rule |
| --- | --- |
| `insufficient_data` | fewer than `MIN_SAMPLES_FOR_STATUS` (default 3) measurements |
| `available` | at least 90 % `ok` |
| `unreachable` | at least 80 % `failed` |
| `partial` | anything in between |

History uses the same rules per hour or per day bucket.

**Confidence:** `corroborated` when agents of at least `MIN_CORROBORATING_OWNERS` (default 2) different accounts contributed to the window; otherwise `single_vantage`.

## Vantage: community vs datacenter

Agents declare a network type. Cloud, VPS and datacenter agents (including the built-in reference agent) form the **datacenter** vantage; all others form the **community** vantage. The two are never mixed. A datacenter result says how a service behaves from a hosting network in that country; it says little about what households or mobile users there experience. The map shows the community layer by default.

## Location

Agent location is **self-declared** by the volunteer. The reference agent derives its country from Cloudflare's public trace endpoint or from `REFERENCE_AGENT_COUNTRY`. Independent GeoIP verification is on the roadmap. Treat country attribution with corresponding caution.

## Map boundaries

The interactive map uses [Natural Earth v5.1.2](https://github.com/nvkelso/natural-earth-vector/tree/v5.1.2/geojson), public-domain 1:10m data: `ne_10m_admin_0_countries.geojson`, `ne_10m_admin_0_countries_ind.geojson` and `ne_10m_admin_0_boundary_lines_disputed_areas.geojson`. The files are bundled locally, simplified at a tolerance of 0.025 degrees and stored at four decimal places. Each polygon has a unique Natural Earth admin-0 identifier; monitoring data and navigation use the separate supported ISO country code.

The default **India (official claims)** view uses the India-viewpoint polygons for India, Pakistan and China, including India's claimed areas administered by Pakistan or China; the separate Siachen feature is absorbed into the India polygon. Other countries retain Natural Earth's default geometry. **Current administration** displays the default Natural Earth polygons. Dashed lines identify selected disputed or claim boundaries from the source. Neither view resolves sovereignty disputes, and country-level availability colors do not imply observations across every part of a displayed polygon. The geographic selector never changes measurement attribution.

## What results do not mean

- `unreachable` does **not** mean blocked or censored. Outages, routing incidents, DNS misconfiguration, local network policies, captive portals and deliberate interference can all produce the same observation.
- `available` from a single vantage does not mean a service works for everyone in that country.
- Absence of data means nothing about availability.

For interference research, see [OONI](https://ooni.org/); for infrastructure measurements, see [RIPE Atlas](https://atlas.ripe.net/).

## Alerts

A public alert event is created when the status of a service × country × vantage changes between `available`, `partial` and `unreachable`. Transitions to or from `insufficient_data` do not create alerts. Each event carries the counts behind it, the most common failing stage, the confidence, and a fixed disclaimer.

## Changes to the methodology

The methodology version is published with every API response that depends on it. Changes to thresholds or validators are made by pull request, documented here, and announced in the release notes.
