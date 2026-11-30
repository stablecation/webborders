# webborders-agent

Volunteer monitoring agent for [WebBorders](../README.md). Standard library only, Python 3.9+.

```bash
pip install .
webborders-agent check --server https://<server>                 # dry run, submits nothing
WEBBORDERS_SERVER=https://<server> WEBBORDERS_AGENT_KEY=wbk_... webborders-agent run
```

Or with Docker:

```bash
docker build -t webborders-agent .
docker run -d --restart unless-stopped -e WEBBORDERS_SERVER=https://<server> -e WEBBORDERS_AGENT_KEY=wbk_... webborders-agent
```

Full documentation, including safety limits and what data is sent: [docs/AGENT.md](../docs/AGENT.md).

Licensed under the Apache License 2.0.
