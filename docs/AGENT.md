# Monitoring agent

The WebBorders agent is a small Python package (standard library only, Python 3.9+) that measures reviewed public endpoints and reports the results to a WebBorders server.

## Before you start

- Only run the agent on a network you are allowed to use. Some networks forbid automated traffic.
- Consider your personal risk. The agent only contacts well-known public services and the WebBorders server, but in some places any measurement activity can attract attention.
- The server never publishes your IP address. Your agent is shown publicly only by a pseudonymous ID, its declared country and network type.

## 1. Get a key

Create an account on the WebBorders instance, open **My agents → New agent key**, and declare the country and network type the agent runs in. Choose *Cloud / datacenter / VPS* for servers; those results are reported in the separate datacenter layer. The key (`wbk_…`) is shown once.

## 2. Install and run

### Docker

```bash
curl -fsSL -o webborders-agent.zip https://<server>/api/v1/downloads/agent.zip
unzip webborders-agent.zip -d webborders-agent && cd webborders-agent
docker build -t webborders-agent .
docker run -d --name webborders-agent --restart unless-stopped \
  -e WEBBORDERS_SERVER=https://<server> \
  -e WEBBORDERS_AGENT_KEY=wbk_... \
  webborders-agent
```

### Python

```bash
python3 -m venv ~/.webborders && . ~/.webborders/bin/activate
pip install ./webborders-agent
WEBBORDERS_SERVER=https://<server> WEBBORDERS_AGENT_KEY=wbk_... webborders-agent run
```

### Windows (PowerShell)

```powershell
py -m venv $HOME\webborders; & $HOME\webborders\Scripts\Activate.ps1
pip install .\webborders-agent
$env:WEBBORDERS_SERVER="https://<server>"; $env:WEBBORDERS_AGENT_KEY="wbk_..."
webborders-agent run
```

## Commands

| Command | Purpose |
| --- | --- |
| `webborders-agent run` | Fetch tasks, measure, submit; repeat every server-provided interval (minimum 5 minutes, with jitter). `--once` runs one cycle. `--concurrency 1-5` (default 3). |
| `webborders-agent check` | Dry run: measure the public target list locally and print results. Nothing is submitted. `--service <slug>`, `--json`. |
| `webborders-agent detect-country` | Print the country Cloudflare's public trace endpoint reports for your connection, to help you declare it correctly. |

Configuration via flags or environment: `WEBBORDERS_SERVER`, `WEBBORDERS_AGENT_KEY`, `WEBBORDERS_ALLOW_INSECURE_SERVER` (plain HTTP server URL; local development only).

## What a measurement contains

For each target: DNS answers (addresses only) and timing; TCP connect address, port and timing; TLS version, cipher, certificate subject, issuer and expiry; HTTP status, time to first byte, body size, body SHA-256, whether the expected marker was found, and any redirect target host. Response bodies themselves are never uploaded.

## Safety limits (enforced locally)

- Targets come only from the server's reviewed adapters and are re-validated by the agent.
- HTTPS on port 443, public DNS names only, GET or HEAD only.
- DNS answers in private, loopback, link-local, CGNAT or reserved ranges are refused.
- Redirects are recorded but not followed outside the adapter's allow-list.
- Response reading stops at the adapter's byte limit (≤ 1 MiB).
- Minimum interval 5 minutes; failed submissions are retried later with a bounded queue.
- If the server rejects the key (revoked or suspended) the agent stops.

## Revoking

Revoke a key at any time from **My agents**. It stops working immediately; accepted measurements remain part of the public dataset.
