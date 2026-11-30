"""Optional country hint using Cloudflare's public trace endpoint. Only the country code is kept."""
from __future__ import annotations

import ssl
import urllib.request
from typing import Optional

from webborders_agent import USER_AGENT

TRACE_URL = "https://www.cloudflare.com/cdn-cgi/trace"


def parse_trace(text: str) -> dict:
    values = dict(line.split("=", 1) for line in text.splitlines() if "=" in line)
    country = values.get("loc", "").upper()
    if len(country) != 2 or not country.isalpha() or country in ("XX", "T1"):
        return {}
    return {"country": country}


def detect_location(timeout: float = 5.0) -> Optional[dict]:
    request = urllib.request.Request(TRACE_URL, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout, context=ssl.create_default_context()) as response:
            return parse_trace(response.read(4096).decode("utf-8", errors="replace")) or None
    except OSError:
        return None
