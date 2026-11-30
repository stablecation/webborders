# Roadmap

Milestones describe intent, not dated commitments. Scoped, claimable work items are in [docs/CONTRIBUTOR_TASKS.md](docs/CONTRIBUTOR_TASKS.md).

## M0 · Foundations ✅

- Repository layout, Apache-2.0 licence, contributor documentation, code of conduct, security policy
- CI for backend, agent and frontend; Docker Compose for local and self-hosted installs

## M1 · Minimal viable platform ✅

- Standard-library-only agent with DNS, TCP, TLS and HTTP checks and local safety checks
- Authenticated ingestion with validation, duplicate detection, frequency limits and hourly budgets
- Ten reviewed service adapters
- Dashboard, world map, service and country pages, history, comparison, coverage, data quality, methodology
- JSON/CSV exports, RSS alert feed, signed webhooks
- Email + password accounts, agent key management, moderation tools
- Built-in reference agent, clearly labelled as datacenter vantage

## M2 · Trust and verification (next)

- Optional offline GeoIP/ASN verification of declared agent locations
- Email ownership verification for new accounts (closes the remaining way to infer whether an address is registered)
- Corroboration that requires network diversity (distinct ASNs), not just distinct accounts
- Signed agent releases and reproducible container images
- Webhook retries with exponential backoff
- Playwright end-to-end tests in CI

## M3 · Depth

- Sub-national regions (ISO 3166-2)
- IPv4/IPv6-specific measurements
- Resolver comparison (system resolver vs DNS-over-HTTPS), reported as an observation
- HTTP/3 (QUIC) reachability

## M4 · Ecosystem

- Translations of the interface and documentation
- Contextual links to OONI Explorer and RIPE Atlas for further investigation
- Helm chart and additional deployment targets
- Raw-measurement retention policies with roll-up to hourly aggregates

## Non-goals

- Automatically attributing failures to censorship, governments or ISPs
- Measuring arbitrary user-supplied URLs
- Any paid or proprietary dependency for core functionality
