# Writing a service adapter

An adapter tells WebBorders which public endpoint of a service volunteers may measure and what a healthy response looks like. It is one small Python file. You do not need to know FastAPI, MongoDB or React.

## 1. Pick an endpoint

Good targets are:

- **Public and stable** – a home page, a status endpoint, `robots.txt`, a documented health or "generate_204" URL.
- **Cheap for the operator** – small responses, no search queries, no API calls that cost money or count against quotas.
- **Allowed** – the service's terms of service and `robots.txt` do not forbid automated access to it.
- **Non-personal** – no login, cookies, user content or tracking parameters.

Each agent requests each target at most every 5 minutes. Avoid endpoints that would be harmed by that.

## 2. Create the file

Create `backend/webborders/adapters/services/<slug>.py` (use underscores in the file name if the slug has hyphens):

```python
from webborders.adapters.base import ServiceAdapter, Target

ADAPTER = ServiceAdapter(
    slug="tor-project",                       # lowercase, hyphen-separated, unique
    name="Tor Project",
    category="infrastructure",               # see CATEGORIES in adapters/base.py
    kind="website",                          # website | api | infrastructure
    description="Website of the Tor Project, which develops free software for online anonymity.",
    homepage="https://www.torproject.org",
    targets=(
        Target(
            id="home",
            url="https://www.torproject.org/",
            description="Project home page",
            expected_status=(200,),
            body_marker="Tor Project",       # optional: text that must appear in the first bytes
        ),
    ),
    tags=("privacy", "anonymity"),
    maintainers=("your-github-handle",),
)
```

The registry discovers the module automatically. A module must expose a variable called `ADAPTER`.

### Target fields

| Field | Default | Rules |
| --- | --- | --- |
| `id` | – | lowercase slug, unique within the adapter |
| `url` | – | `https://`, port 443, public DNS name, no IP literal, no credentials |
| `method` | `GET` | `GET` or `HEAD` |
| `expected_status` | `(200,)` | HTTP codes that count as success |
| `body_marker` | `None` | 1–128 characters; requires `GET`; checked within `max_body_bytes` |
| `max_body_bytes` | 262144 | at most 1 MiB |
| `allow_redirect_hosts` | `()` | hosts the target may redirect to; redirects are reported, never followed elsewhere |

An adapter needs 1–5 targets, a description of 10–280 characters and an `https://` homepage.

## 3. Validate locally

```bash
cd backend
pytest tests/test_adapters.py      # every adapter must pass the contract checks
cd ../agent
webborders-agent check --server http://localhost:8001 --allow-insecure-server --service tor-project
```

`check` measures your new target from your machine without submitting anything.

## 4. Open a pull request

Use the "New service adapter" issue template or go straight to a PR. Include:

- why the service matters for availability monitoring,
- a link showing automated access to the endpoint is permitted,
- the output of `webborders-agent check --service <slug>`.

Maintainers review every new target. After merge and deployment, agents pick it up on their next cycle.

## Retiring an adapter

Delete the file. The service is marked `retired`, disappears from agent task lists and stops accepting measurements; its history stays available.

## How classification uses your adapter

| Observation | Outcome | Stage / reason |
| --- | --- | --- |
| DNS, TCP, TLS or HTTP phase fails | `failed` | that stage, error code |
| HTTP status not in `expected_status` | `partial` | `http` / `unexpected_status` |
| `body_marker` set but not found | `partial` | `http` / `unexpected_content` |
| Total time above `SLOW_RESPONSE_THRESHOLD_MS` | `partial` | `performance` / `slow_response` |
| Everything as expected | `ok` | – |
