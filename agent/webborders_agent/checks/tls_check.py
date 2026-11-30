from __future__ import annotations

import socket
import ssl
import time
from datetime import datetime, timezone
from typing import Optional

from webborders_agent.checks.base import Check, ProbeContext, elapsed_ms

_VERIFY_CODES = {10: "cert_expired", 62: "hostname_mismatch"}


def _name_field(entries, *keys) -> Optional[str]:
    flat = {k: v for entry in entries or () for (k, v) in entry}
    for key in keys:
        if flat.get(key):
            return str(flat[key])[:256]
    return None


def _not_after(cert: dict) -> Optional[str]:
    raw = cert.get("notAfter")
    if not raw:
        return None
    try:
        return datetime.fromtimestamp(ssl.cert_time_to_seconds(raw), tz=timezone.utc).isoformat()
    except ValueError:
        return None


class TLSCheck(Check):
    """Performs a fully verified TLS handshake using the operating system's trust store."""

    name = "tls"

    def run(self, ctx: ProbeContext) -> dict:
        context = ssl.create_default_context()
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        start = time.perf_counter()
        try:
            ctx.tls_sock = context.wrap_socket(ctx.sock, server_hostname=ctx.host)
        except ssl.SSLCertVerificationError as exc:
            return self.failure(start, _VERIFY_CODES.get(getattr(exc, "verify_code", None), "cert_invalid"))
        except socket.timeout:
            return self.failure(start, "timeout")
        except ConnectionResetError:
            return self.failure(start, "reset")
        except ssl.SSLError:
            return self.failure(start, "handshake_failed")
        except OSError:
            return self.failure(start, "other")
        duration = elapsed_ms(start)
        cert = ctx.tls_sock.getpeercert() or {}
        cipher = ctx.tls_sock.cipher()
        return {
            "ok": True,
            "duration_ms": duration,
            "version": ctx.tls_sock.version(),
            "cipher": cipher[0][:64] if cipher else None,
            "cert_subject": _name_field(cert.get("subject"), "commonName"),
            "cert_issuer": _name_field(cert.get("issuer"), "organizationName", "commonName"),
            "cert_not_after": _not_after(cert),
            "error": None,
        }
