# Proposed contributor tasks

<!-- Generated from contributor-tasks.json by scripts/render_contributor_tasks.py. Do not edit by hand. -->

Proposed work items for contributors. Claim one by opening or commenting on an issue before starting. 30 tasks are listed. Each has acceptance criteria so reviewers and contributors agree on "done".

| ID | Area | Level | Title |
| --- | --- | --- | --- |
| WB-001 | adapters | beginner | Add a Tor Project website adapter |
| WB-002 | adapters | beginner | Add a Wikidata adapter |
| WB-003 | adapters | beginner | Add a Mozilla website adapter |
| WB-004 | adapters | intermediate | Add a second YouTube target for the thumbnail CDN |
| WB-005 | i18n | beginner | Add a Spanish interface translation |
| WB-006 | i18n | intermediate | Add a language switcher |
| WB-007 | frontend | beginner | Accessible table alternative to the world map |
| WB-008 | frontend | intermediate | Seven-day sparklines in the service directory |
| WB-009 | frontend | intermediate | Shareable URLs for History and Compare |
| WB-010 | frontend | beginner | Component tests for status and vantage badges |
| WB-011 | testing | advanced | Playwright end-to-end tests in CI |
| WB-012 | agent | intermediate | IPv4 and IPv6 specific measurements |
| WB-013 | agent | advanced | Resolver comparison with DNS-over-HTTPS |
| WB-014 | agent | beginner | systemd unit for the agent |
| WB-015 | agent | advanced | Signed agent releases |
| WB-016 | agent | beginner | Raspberry Pi tutorial |
| WB-017 | backend | intermediate | Optional offline GeoIP verification of agent country |
| WB-018 | backend | intermediate | Network diversity for corroboration |
| WB-019 | backend | beginner | HTTP caching headers for public endpoints |
| WB-020 | backend | beginner | NDJSON export format |
| WB-021 | backend | advanced | Retention policy with hourly roll-ups |
| WB-022 | backend | intermediate | Webhook retries with backoff |
| WB-023 | backend | beginner | Filters for the RSS alert feed |
| WB-024 | security | intermediate | Optional TOTP two-factor authentication |
| WB-025 | security | intermediate | Password reset via operator-configured SMTP |
| WB-026 | docs | beginner | Volunteer safety guide |
| WB-027 | docs | beginner | Translate CONTRIBUTING.md |
| WB-028 | integrations | advanced | Context links to OONI Explorer |
| WB-029 | devops | intermediate | Helm chart |
| WB-030 | data | advanced | Sub-national regions |

## WB-001 · Add a Tor Project website adapter

**Area:** adapters · **Level:** beginner

Monitor the reachability of www.torproject.org, a key resource for people seeking online privacy.

Acceptance criteria:

- [ ] New file backend/webborders/adapters/services/tor_project.py with slug 'tor-project' and one GET target
- [ ] The target uses a body_marker that is present on the current home page
- [ ] pytest tests/test_adapters.py passes
- [ ] The PR includes output of 'webborders-agent check --service tor-project'

Start in: `backend/webborders/adapters/services/`

## WB-002 · Add a Wikidata adapter

**Area:** adapters · **Level:** beginner

Add the Wikidata main page as a reference-category service next to Wikipedia.

Acceptance criteria:

- [ ] Adapter with slug 'wikidata', category 'reference', at least one target
- [ ] No query or SPARQL endpoints are used
- [ ] Adapter contract tests pass

Start in: `backend/webborders/adapters/services/`

## WB-003 · Add a Mozilla website adapter

**Area:** adapters · **Level:** beginner

Monitor www.mozilla.org, commonly used to download Firefox.

Acceptance criteria:

- [ ] Adapter with slug 'mozilla' and a stable target with an expected status list that matches current behaviour
- [ ] Any redirect host is listed in allow_redirect_hosts and documented in the PR
- [ ] Adapter contract tests pass

Start in: `backend/webborders/adapters/services/`

## WB-004 · Add a second YouTube target for the thumbnail CDN

**Area:** adapters · **Level:** intermediate

Video sites often fail partially: the page loads but media hosts do not. Add a target on a stable, non-personal static asset host used by YouTube.

Acceptance criteria:

- [ ] A second target is added to the existing YouTube adapter with a documented rationale
- [ ] The chosen URL is public, small, cacheable and not tied to a specific user's content
- [ ] Service detail page shows both targets with separate evidence
- [ ] Adapter contract tests pass

Start in: `backend/webborders/adapters/services/youtube.py`

## WB-005 · Add a Spanish interface translation

**Area:** i18n · **Level:** beginner

Translate the interface strings into Spanish.

Acceptance criteria:

- [ ] New file frontend/src/i18n/locales/es.json with every key from en.json
- [ ] Locale registered in frontend/src/i18n/index.js
- [ ] The i18n unit test passes
- [ ] Status terms keep their neutral meaning (no wording that implies blocking)

Start in: `frontend/src/i18n/locales/`, `frontend/src/i18n/index.js`

## WB-006 · Add a language switcher

**Area:** i18n · **Level:** intermediate

Let visitors choose a language from the navigation bar once more than one locale exists.

Acceptance criteria:

- [ ] Switcher appears only when LOCALES has more than one entry
- [ ] Choice persists in localStorage and sets the html lang attribute
- [ ] Keyboard accessible, with a data-testid on the trigger and each option
- [ ] Unit test for the persistence logic

Start in: `frontend/src/components/layout/Navbar.jsx`, `frontend/src/i18n/index.js`

## WB-007 · Accessible table alternative to the world map

**Area:** frontend · **Level:** beginner

Screen-reader and keyboard users need the map's data in a table.

Acceptance criteria:

- [ ] Map page offers a 'View as table' toggle listing every country with data and its status
- [ ] Table is sortable by country and status
- [ ] Countries without data are not listed as having a status
- [ ] Passes an axe accessibility check with no serious violations

Start in: `frontend/src/pages/MapPage.jsx`

## WB-008 · Seven-day sparklines in the service directory

**Area:** frontend · **Level:** intermediate

Show a small daily availability trend next to each service.

Acceptance criteria:

- [ ] Each service row shows a sparkline of daily ok ratios for the community vantage
- [ ] Days with insufficient data are rendered as gaps, never as zero
- [ ] No more than one extra API request per page load (add a batched endpoint if needed, with tests)

Start in: `frontend/src/pages/Services.jsx`, `backend/webborders/routers/services.py`

## WB-009 · Shareable URLs for History and Compare

**Area:** frontend · **Level:** intermediate

Keep selected services, countries, vantage and range in the URL so views can be shared.

Acceptance criteria:

- [ ] Filters are read from and written to query parameters
- [ ] Opening a shared URL restores the same view
- [ ] Invalid parameters fall back to defaults without errors

Start in: `frontend/src/pages/History.jsx`, `frontend/src/pages/Compare.jsx`

## WB-010 · Component tests for status and vantage badges

**Area:** frontend · **Level:** beginner

Add React Testing Library tests for StatusBadge and VantageBadge.

Acceptance criteria:

- [ ] Tests cover every status, both confidence levels and both vantages
- [ ] A datacenter badge never renders the word 'country-wide'
- [ ] Tests run in CI with 'yarn test'

Start in: `frontend/src/components/common/`

## WB-011 · Playwright end-to-end tests in CI

**Area:** testing · **Level:** advanced

Run the stack with Docker Compose in CI and exercise the main public and contributor flows in a browser.

Acceptance criteria:

- [ ] New workflow job starts docker compose, waits for /api/v1/health and runs Playwright
- [ ] Covers: dashboard loads, map renders, service detail, register, create and revoke an agent key, create a webhook
- [ ] Uses a throwaway database and no external network targets beyond the reviewed adapters
- [ ] Artifacts (traces, screenshots) uploaded on failure

Start in: `.github/workflows/`, `e2e/`

## WB-012 · IPv4 and IPv6 specific measurements

**Area:** agent · **Level:** intermediate

Record which address family was used and optionally measure both.

Acceptance criteria:

- [ ] Agent reports the address family of the TCP connection
- [ ] Optional flag to measure each target over both families when available
- [ ] Server stores the family; aggregation can filter by it; existing clients remain valid
- [ ] Agent stays standard-library only; tests added on both sides

Start in: `agent/webborders_agent/checks/`, `backend/webborders/models.py`

## WB-013 · Resolver comparison with DNS-over-HTTPS

**Area:** agent · **Level:** advanced

Compare system-resolver answers with a public DoH resolver and report divergence as a neutral flag.

Acceptance criteria:

- [ ] Opt-in agent setting; disabled by default
- [ ] Divergence is attached as a flag, never as a rejection or a status change
- [ ] UI wording describes the difference without attributing a cause
- [ ] Methodology document updated

Start in: `agent/webborders_agent/checks/dns_check.py`, `backend/webborders/validation.py`, `docs/METHODOLOGY.md`

## WB-014 · systemd unit for the agent

**Area:** agent · **Level:** beginner

Provide a hardened systemd service file for Linux hosts.

Acceptance criteria:

- [ ] agent/contrib/webborders-agent.service runs as an unprivileged user with NoNewPrivileges, ProtectSystem=strict and a restart policy
- [ ] Key is read from an EnvironmentFile with restrictive permissions
- [ ] docs/AGENT.md documents installation

Start in: `agent/contrib/`, `docs/AGENT.md`

## WB-015 · Signed agent releases

**Area:** agent · **Level:** advanced

Publish versioned agent packages and container images with verifiable signatures.

Acceptance criteria:

- [ ] Release workflow builds a wheel and a multi-arch image on tags
- [ ] Artifacts are signed with Sigstore keyless signing
- [ ] docs/AGENT.md explains how to verify a release
- [ ] Contribute page links to the latest release when the repository URL is configured

Start in: `.github/workflows/`, `docs/AGENT.md`

## WB-016 · Raspberry Pi tutorial

**Area:** agent · **Level:** beginner

Write a step-by-step guide for running the agent on a Raspberry Pi at home.

Acceptance criteria:

- [ ] docs/guides/raspberry-pi.md covers OS setup, Docker or Python install, key handling and updates
- [ ] Tested on at least one Pi model, stated in the guide
- [ ] Linked from docs/AGENT.md

Start in: `docs/guides/`

## WB-017 · Optional offline GeoIP verification of agent country

**Area:** backend · **Level:** intermediate

Use a freely licensed offline database to compare an agent's declared country with its connection, without storing the IP.

Acceptance criteria:

- [ ] Disabled unless an operator configures a database path
- [ ] Check runs in memory at task fetch time; only the result (match / mismatch / unknown) is stored
- [ ] location_source becomes 'geoip_verified' on match; mismatches are shown to the owner and admin only
- [ ] Documentation states the database licence and attribution requirements

Start in: `backend/webborders/routers/agent_api.py`, `backend/webborders/models.py`

## WB-018 · Network diversity for corroboration

**Area:** backend · **Level:** intermediate

Require agents on different ASNs, not just different accounts, before marking a status corroborated.

Acceptance criteria:

- [ ] New setting MIN_CORROBORATING_ASNS (default 1 keeps current behaviour)
- [ ] Aggregation counts distinct declared ASNs; agents without ASN count as one group
- [ ] Methodology page shows the new rule
- [ ] Unit tests for the aggregation

Start in: `backend/webborders/aggregation.py`, `backend/webborders/config.py`

## WB-019 · HTTP caching headers for public endpoints

**Area:** backend · **Level:** beginner

Add short Cache-Control max-age values to public read endpoints to reduce load.

Acceptance criteria:

- [ ] Public GET endpoints send Cache-Control: public, max-age=60 (configurable)
- [ ] Authenticated, admin and agent endpoints keep no-store
- [ ] Tests assert the headers

Start in: `backend/server.py`

## WB-020 · NDJSON export format

**Area:** backend · **Level:** beginner

Add newline-delimited JSON as an export format for streaming tools.

Acceptance criteria:

- [ ] New exporter in backend/webborders/exports/ registered as 'ndjson'
- [ ] Appears in /api/v1/export/formats and as a button on export panels
- [ ] Each line is a valid JSON object; licence and methodology metadata are preserved
- [ ] Tests added

Start in: `backend/webborders/exports/`

## WB-021 · Retention policy with hourly roll-ups

**Area:** backend · **Level:** advanced

Keep raw measurements for a configurable period and preserve history as hourly aggregates.

Acceptance criteria:

- [ ] Scheduled job rolls raw measurements older than RAW_RETENTION_DAYS into an hourly aggregate collection
- [ ] History and export endpoints read seamlessly from both
- [ ] Job is idempotent and never drops data that has not been rolled up
- [ ] Disabled by default; documented in SELF_HOSTING.md

Start in: `backend/webborders/aggregation.py`

## WB-022 · Webhook retries with backoff

**Area:** backend · **Level:** intermediate

Retry failed webhook deliveries a few times with exponential backoff before counting a failure.

Acceptance criteria:

- [ ] Up to 3 attempts with increasing delay; delivery log shows each attempt
- [ ] Retries survive a process restart or are explicitly documented as best-effort
- [ ] SSRF checks run on every attempt
- [ ] Tests with a local test server

Start in: `backend/webborders/alerts.py`

## WB-023 · Filters for the RSS alert feed

**Area:** backend · **Level:** beginner

Allow /api/v1/alerts/rss?service=...&country=... like the JSON feed.

Acceptance criteria:

- [ ] Same validation as /api/v1/alerts
- [ ] Channel title reflects the filters
- [ ] Alerts page shows a copyable filtered RSS link
- [ ] Tests added

Start in: `backend/webborders/routers/insights.py`, `frontend/src/pages/Alerts.jsx`

## WB-024 · Optional TOTP two-factor authentication

**Area:** security · **Level:** intermediate

Let contributors and the admin protect their accounts with an authenticator app.

Acceptance criteria:

- [ ] Enrol, verify and disable flows on the account page
- [ ] Recovery codes shown once and stored hashed
- [ ] Login requires the code when enabled; attempts are rate limited
- [ ] No external service dependency

Start in: `backend/webborders/routers/auth.py`, `frontend/src/pages/Account.jsx`

## WB-025 · Password reset via operator-configured SMTP

**Area:** security · **Level:** intermediate

Allow password resets when an operator configures their own SMTP server.

Acceptance criteria:

- [ ] Disabled unless SMTP settings are present; the login page hides the link otherwise
- [ ] Single-use, hashed tokens expiring after one hour
- [ ] Response does not reveal whether an email is registered
- [ ] All sessions are invalidated after a reset

Start in: `backend/webborders/routers/auth.py`, `frontend/src/pages/Auth.jsx`

## WB-026 · Volunteer safety guide

**Area:** docs · **Level:** beginner

Write plain-language guidance on personal risk, network permissions and what the agent sends.

Acceptance criteria:

- [ ] docs/guides/volunteer-safety.md reviewed by at least one maintainer
- [ ] Explains what data leaves the device and what the server publishes
- [ ] Linked from the Contribute page and docs/AGENT.md

Start in: `docs/guides/`

## WB-027 · Translate CONTRIBUTING.md

**Area:** docs · **Level:** beginner

Provide the contributing guide in another language.

Acceptance criteria:

- [ ] docs/i18n/<lang>/CONTRIBUTING.md mirrors the English version
- [ ] Header states the English version is authoritative and the date of translation

Start in: `docs/i18n/`

## WB-028 · Context links to OONI Explorer

**Area:** integrations · **Level:** advanced

On service × country views, offer a link to related OONI measurements so users can investigate interference with appropriate tools.

Acceptance criteria:

- [ ] Link built from the service's homepage domain and the country code; no data copied from OONI
- [ ] Clearly labelled as an external resource with its own methodology
- [ ] No change to WebBorders status or wording

Start in: `frontend/src/pages/ServiceDetail.jsx`, `frontend/src/pages/CountryDetail.jsx`

## WB-029 · Helm chart

**Area:** devops · **Level:** intermediate

Package the backend and frontend for Kubernetes.

Acceptance criteria:

- [ ] deploy/helm/webborders with values for image tags, secrets references and ingress
- [ ] Secrets come from existing Kubernetes secrets, never from values files
- [ ] helm lint and a kind-based install run in CI

Start in: `deploy/helm/`

## WB-030 · Sub-national regions

**Area:** data · **Level:** advanced

Allow agents to declare an ISO 3166-2 region and show regional breakdowns where enough data exists.

Acceptance criteria:

- [ ] Optional region field on agents, validated against ISO 3166-2
- [ ] Region shown only when at least 3 distinct agents report from it, to protect volunteer privacy
- [ ] Country aggregates unchanged
- [ ] Methodology and privacy documentation updated

Start in: `backend/webborders/models.py`, `backend/webborders/aggregation.py`, `frontend/src/pages/CountryDetail.jsx`
