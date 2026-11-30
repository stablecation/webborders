from __future__ import annotations

import json
import ssl
import urllib.error
import urllib.request
from urllib.parse import urlsplit

from webborders_agent import USER_AGENT, __version__


class ApiError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(f"HTTP {status}: {message}")
        self.status = status
        self.message = message


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class ApiClient:
    """Talks to a WebBorders server. Never follows redirects, so the agent key cannot leak to another host."""

    def __init__(self, server: str, key: str | None = None, allow_insecure: bool = False, timeout: float = 20.0):
        parts = urlsplit(server)
        if parts.scheme not in ("https", "http") or not parts.hostname:
            raise ValueError("server must be an absolute http(s) URL")
        if parts.scheme != "https" and not allow_insecure:
            raise ValueError("refusing to send data over plain http; pass --allow-insecure-server for local development")
        self.base = server.rstrip("/")
        self.key = key
        self.timeout = timeout
        handlers = [_NoRedirect(), urllib.request.HTTPSHandler(context=ssl.create_default_context())]
        self._opener = urllib.request.build_opener(*handlers)

    def _request(self, method: str, path: str, payload=None, auth: bool = True) -> dict:
        headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
        data = None
        if payload is not None:
            data = json.dumps(payload, separators=(",", ":")).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if auth:
            if not self.key:
                raise ValueError("an agent key is required")
            headers["Authorization"] = f"Bearer {self.key}"
        request = urllib.request.Request(self.base + path, data=data, method=method, headers=headers)
        try:
            with self._opener.open(request, timeout=self.timeout) as response:
                raw = response.read(5_000_000)
        except urllib.error.HTTPError as exc:
            detail = exc.read(2000).decode("utf-8", errors="replace")
            try:
                detail = json.loads(detail).get("detail", detail)
            except (ValueError, AttributeError):
                pass
            raise ApiError(exc.code, str(detail)) from None
        return json.loads(raw or b"{}")

    def tasks(self) -> dict:
        return self._request("GET", "/api/v1/agent/tasks")

    def submit(self, measurements: list) -> dict:
        return self._request("POST", "/api/v1/agent/measurements", {"agent_version": __version__, "measurements": measurements})

    def public_targets(self) -> dict:
        return self._request("GET", "/api/v1/targets", auth=False)
