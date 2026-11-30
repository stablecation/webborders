"""SSRF protection for every outbound request the server makes on behalf of users (webhooks)."""
import http.client
import ipaddress
import socket
import ssl
from typing import Optional
from urllib.parse import urlsplit

BLOCKED_SUFFIXES = (
    ".local", ".localhost", ".internal", ".lan", ".home.arpa", ".corp", ".intranet",
    ".test", ".example", ".invalid", ".svc", ".cluster.local",
)


class UnsafeURL(Exception):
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


def check_public_url(url: str, allow_http: bool = False) -> tuple[str, str, int, str]:
    if len(url) > 512:
        raise UnsafeURL("URL is too long")
    parts = urlsplit(url.strip())
    allowed_schemes = ("https", "http") if allow_http else ("https",)
    if parts.scheme not in allowed_schemes:
        raise UnsafeURL("URL must use https")
    if parts.username or parts.password:
        raise UnsafeURL("URL must not contain credentials")
    host = (parts.hostname or "").rstrip(".").lower()
    if not host:
        raise UnsafeURL("URL has no hostname")
    try:
        ipaddress.ip_address(host)
        is_ip_literal = True
    except ValueError:
        is_ip_literal = False
    if is_ip_literal:
        raise UnsafeURL("IP address URLs are not allowed; use a public hostname")
    if host == "localhost" or "." not in host or host.endswith(BLOCKED_SUFFIXES):
        raise UnsafeURL("Private or internal hostnames are not allowed")
    try:
        port = parts.port or (443 if parts.scheme == "https" else 80)
    except ValueError as exc:
        raise UnsafeURL("Invalid port") from exc
    allowed_ports = {443, 8443} | ({80, 8080} if allow_http else set())
    if port not in allowed_ports:
        raise UnsafeURL("Port is not allowed")
    path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
    return parts.scheme, host, port, path


def resolve_public(host: str, port: int) -> list[str]:
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise UnsafeURL("Hostname does not resolve") from exc
    addresses = list(dict.fromkeys(info[4][0] for info in infos))
    if not addresses or not all(is_public_ip(a) for a in addresses):
        raise UnsafeURL("Hostname resolves to a private or reserved address")
    return addresses


def post_json(url: str, body: bytes, headers: dict, timeout: float = 5.0, allow_http: bool = False) -> tuple[Optional[int], Optional[str]]:
    """POST to a validated public URL, pinning the connection to the validated IP. Never follows redirects."""
    try:
        scheme, host, port, path = check_public_url(url, allow_http)
        address = resolve_public(host, port)[0]
    except UnsafeURL as exc:
        return None, f"unsafe_url: {exc}"
    sock = None
    try:
        sock = socket.create_connection((address, port), timeout=timeout)
        if scheme == "https":
            sock = ssl.create_default_context().wrap_socket(sock, server_hostname=host)
        conn = http.client.HTTPConnection(host, port, timeout=timeout)
        conn.sock = sock
        host_header = host if port in (80, 443) else f"{host}:{port}"
        conn.request("POST", path, body=body, headers={**headers, "Host": host_header})
        response = conn.getresponse()
        response.read(4096)
        return response.status, None
    except socket.timeout:
        return None, "timeout"
    except ssl.SSLError:
        return None, "tls_error"
    except (OSError, http.client.HTTPException):
        return None, "connection_error"
    finally:
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass
