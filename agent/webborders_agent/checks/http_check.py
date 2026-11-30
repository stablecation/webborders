from __future__ import annotations

import hashlib
import http.client
import socket
import ssl
import time
from urllib.parse import urljoin, urlsplit

from webborders_agent import USER_AGENT
from webborders_agent.checks.base import Check, ProbeContext, elapsed_ms

REDIRECT_CODES = {301, 302, 303, 307, 308}


def build_request(method: str, host: str, path: str) -> bytes:
    lines = [
        f"{method} {path} HTTP/1.1",
        f"Host: {host}",
        f"User-Agent: {USER_AGENT}",
        "Accept: */*",
        "Accept-Encoding: identity",
        "Connection: close",
        "",
        "",
    ]
    return "\r\n".join(lines).encode("ascii")


class HTTPCheck(Check):
    """Sends one HTTP/1.1 request over the verified TLS connection and inspects a bounded part of the body."""

    name = "http"

    def run(self, ctx: ProbeContext) -> dict:
        sock = ctx.tls_sock or ctx.sock
        start = time.perf_counter()
        try:
            sock.sendall(build_request(ctx.method, ctx.host, ctx.path))
            response = http.client.HTTPResponse(sock, method=ctx.method)
            response.begin()
            ttfb = elapsed_ms(start)
            body = b"" if ctx.method == "HEAD" else response.read(ctx.max_body_bytes)
            truncated = bool(ctx.method != "HEAD" and response.read(1))
        except socket.timeout:
            return self.failure(start, "timeout")
        except ConnectionResetError:
            return self.failure(start, "reset")
        except (http.client.HTTPException, ssl.SSLError, ValueError):
            return self.failure(start, "protocol_error")
        except OSError:
            return self.failure(start, "other")
        redirect_host = None
        location = response.getheader("Location")
        if response.status in REDIRECT_CODES and location:
            ctx.redirect_url = urljoin(f"https://{ctx.host}{ctx.path}", location)
            redirect_host = (urlsplit(ctx.redirect_url).hostname or "")[:255] or None
        marker_found = None
        if ctx.body_marker:
            marker_found = ctx.body_marker.encode("utf-8") in body
        return {
            "ok": True,
            "duration_ms": elapsed_ms(start),
            "ttfb_ms": ttfb,
            "status_code": response.status,
            "body_bytes": len(body),
            "body_truncated": truncated,
            "body_sha256": hashlib.sha256(body).hexdigest(),
            "marker_found": marker_found,
            "redirect_host": redirect_host,
            "error": None,
        }
