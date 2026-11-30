"""Client-side safety rules. The agent refuses to measure anything that is not a public HTTPS endpoint."""
from __future__ import annotations

import ipaddress
from urllib.parse import urlsplit

BLOCKED_SUFFIXES = (
    ".local", ".localhost", ".internal", ".lan", ".home.arpa", ".corp", ".intranet",
    ".test", ".example", ".invalid",
)


class UnsafeTarget(Exception):
    pass


def is_public_ip(value: str) -> bool:
    try:
        ip = ipaddress.ip_address(value.split("%")[0])
    except ValueError:
        return False
    if ip.version == 6 and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    if (
        ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast
        or ip.is_reserved or ip.is_unspecified
    ):
        return False
    return ip.is_global


def _is_ip_literal(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def parse_target_url(url: str) -> tuple[str, int, str]:
    """Return (host, port, path) for a safe target or raise UnsafeTarget."""
    parts = urlsplit(url)
    if parts.scheme != "https":
        raise UnsafeTarget("only https targets are allowed")
    if parts.username or parts.password:
        raise UnsafeTarget("credentials in URLs are not allowed")
    host = (parts.hostname or "").lower().rstrip(".")
    if not host or "." not in host or host == "localhost" or host.endswith(BLOCKED_SUFFIXES):
        raise UnsafeTarget("host must be a public domain name")
    if _is_ip_literal(host):
        raise UnsafeTarget("IP literal targets are not allowed")
    try:
        port = parts.port or 443
    except ValueError as exc:
        raise UnsafeTarget("invalid port") from exc
    if port != 443:
        raise UnsafeTarget("only port 443 is allowed")
    path = parts.path or "/"
    if parts.query:
        path += "?" + parts.query
    return host, port, path
