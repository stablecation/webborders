import hashlib
import hmac
import ipaddress
import logging
import re
import secrets
import uuid
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional

import bcrypt
import jwt
from fastapi import Request

from webborders.config import settings
from webborders.timeutil import utcnow

logger = logging.getLogger(__name__)
JWT_ALGORITHM = "HS256"
ACCESS_TTL = timedelta(minutes=15)
AGENT_KEY_RE = re.compile(r"^wbk_([0-9a-f]{12})_([A-Za-z0-9_\-]{40,64})$")


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


# Verified when the account does not exist, so both login outcomes cost one bcrypt check.
DUMMY_PASSWORD_HASH = hash_password(secrets.token_urlsafe(24))


def create_token(session, kind: str) -> str:
    """Tokens are bound to a server-side session (`sid`) and are only valid while that session is."""
    now = utcnow()
    expires = min(now + ACCESS_TTL, session.expires_at) if kind == "access" else session.expires_at
    payload = {"sub": session.user_id, "sid": session.id, "type": kind, "iat": now, "exp": expires, "jti": uuid.uuid4().hex}
    return jwt.encode(payload, settings.jwt_secret, algorithm=JWT_ALGORITHM)


def decode_token(token: str, kind: str, verify_exp: bool = True) -> dict:
    options = {"require": ["exp", "sub", "sid"], "verify_exp": verify_exp}
    payload = jwt.decode(token, settings.jwt_secret, algorithms=[JWT_ALGORITHM], options=options)
    if payload.get("type") != kind:
        raise jwt.InvalidTokenError("wrong token type")
    return payload


def session_id_of(token: Optional[str], kind: str) -> Optional[str]:
    """Session id of a correctly signed token, even an expired one (used to revoke on logout)."""
    if not token:
        return None
    try:
        return decode_token(token, kind, verify_exp=False)["sid"]
    except jwt.InvalidTokenError:
        return None


def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def new_agent_key() -> tuple[str, str, str]:
    """Returns (plaintext key shown once, lookup prefix, sha256 hash stored)."""
    prefix = secrets.token_hex(6)
    key = f"wbk_{prefix}_{secrets.token_urlsafe(32)}"
    return key, prefix, sha256_hex(key)


def parse_agent_key(key: str) -> Optional[str]:
    match = AGENT_KEY_RE.match(key or "")
    return match.group(1) if match else None


def keys_match(key: str, stored_hash: Optional[str]) -> bool:
    return bool(stored_hash) and hmac.compare_digest(sha256_hex(key), stored_hash)


def new_public_id(prefix: str) -> str:
    return f"{prefix}_{secrets.token_hex(4)}"


def new_webhook_secret() -> str:
    return "whsec_" + secrets.token_urlsafe(32)


def sign_payload(secret: str, timestamp: str, body: bytes) -> str:
    message = timestamp.encode("ascii") + b"." + body
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


@dataclass(frozen=True)
class ClientAddress:
    ip: str
    source: str  # "forwarded" or "peer"
    reason: str


def _parse_ip(value: Optional[str]) -> Optional[str]:
    value = (value or "").strip()
    if value.startswith("["):
        value = value[1:].split("]")[0]
    elif value.count(":") == 1:
        value = value.split(":")[0]
    try:
        address = ipaddress.ip_address(value.split("%")[0])
    except ValueError:
        return None
    return str(getattr(address, "ipv4_mapped", None) or address)


def _is_trusted(ip: str, networks: tuple) -> bool:
    address = ipaddress.ip_address(ip)
    return any(address.version == network.version and address in network for network in networks)


def resolve_client_ip(peer: Optional[str], forwarded_for: str, networks: tuple, hops: int) -> ClientAddress:
    """X-Forwarded-For counts only when the connection itself comes from a trusted proxy.

    The client is then the entry written by the outermost trusted proxy (`hops` from the right);
    anything further left was supplied by the client. Every doubt falls back to the connecting address.
    """
    peer_ip = _parse_ip(peer)
    if peer_ip is None:
        return ClientAddress(peer or "unknown", "peer", "the connecting address is not an IP address")
    if not networks:
        return ClientAddress(peer_ip, "peer", "no trusted proxies are configured")
    if not _is_trusted(peer_ip, networks):
        return ClientAddress(peer_ip, "peer", "the connecting address is not a trusted proxy")
    entries = [entry.strip() for entry in (forwarded_for or "").split(",") if entry.strip()]
    if len(entries) < hops:
        return ClientAddress(peer_ip, "peer", "X-Forwarded-For has fewer entries than TRUSTED_PROXY_HOPS")
    chain = [_parse_ip(entry) for entry in entries[-hops:]]
    if None in chain:
        return ClientAddress(peer_ip, "peer", "X-Forwarded-For contains an entry that is not an IP address")
    return ClientAddress(chain[0], "forwarded", "taken from X-Forwarded-For as written by a trusted proxy")


_logged_reasons: set[str] = set()
UNVERIFIED_CLIENT = "unverified"


def server_rewrote_peer(request: Request) -> bool:
    """True when the ASGI server already replaced the connecting address from forwarded headers.

    uvicorn does this for peers in its own --forwarded-allow-ips list (loopback by default) and leaves port 0,
    which a real connection never has. The real peer is then gone and cannot be checked against TRUSTED_PROXIES.
    """
    return request.client is not None and request.client.port == 0


def request_client(request: Request) -> ClientAddress:
    forwarded = ",".join(request.headers.getlist("x-forwarded-for"))
    warning = None
    if server_rewrote_peer(request):
        # Nothing about this request can be verified, so the rewritten address is not believed either:
        # all such requests share one identity that a client cannot choose.
        client = ClientAddress(UNVERIFIED_CLIENT, "peer", "the ASGI server replaced the connecting address before WebBorders could check it")
        warning = ("The ASGI server replaced the connecting address from forwarded headers. Such requests cannot be attributed "
                   "and share one rate-limit identity. Start uvicorn with --no-proxy-headers.")
    else:
        peer = request.client.host if request.client else None
        client = resolve_client_ip(peer, forwarded, settings.trusted_proxies, settings.trusted_proxy_hops)
        if client.source == "peer" and forwarded and settings.trusted_proxies:
            warning = f"Ignoring X-Forwarded-For: {client.reason}. Check TRUSTED_PROXIES and TRUSTED_PROXY_HOPS."
    if warning and warning not in _logged_reasons:
        _logged_reasons.add(warning)
        logger.warning(warning)
    return client


def client_ip(request: Request) -> str:
    return request_client(request).ip


def hash_ip(ip: str) -> str:
    """Keyed, day-rotated hash. Raw IP addresses are never stored."""
    message = f"{date.today().isoformat()}:{ip}".encode("utf-8")
    return hmac.new(settings.ip_hash_secret.encode("utf-8"), message, hashlib.sha256).hexdigest()[:32]


def request_ip_hash(request: Request) -> str:
    return hash_ip(client_ip(request))
