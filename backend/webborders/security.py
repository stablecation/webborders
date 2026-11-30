import hashlib
import hmac
import re
import secrets
import uuid
from datetime import date, timedelta
from typing import Optional

import bcrypt
import jwt
from fastapi import Request

from webborders.config import settings
from webborders.timeutil import utcnow

JWT_ALGORITHM = "HS256"
ACCESS_TTL = timedelta(minutes=15)
REFRESH_TTL = timedelta(days=7)
AGENT_KEY_RE = re.compile(r"^wbk_([0-9a-f]{12})_([A-Za-z0-9_\-]{40,64})$")


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


def create_token(user_id: str, kind: str) -> str:
    now = utcnow()
    ttl = ACCESS_TTL if kind == "access" else REFRESH_TTL
    payload = {"sub": user_id, "type": kind, "iat": now, "exp": now + ttl, "jti": uuid.uuid4().hex}
    return jwt.encode(payload, settings.jwt_secret, algorithm=JWT_ALGORITHM)


def decode_token(token: str, kind: str) -> dict:
    payload = jwt.decode(token, settings.jwt_secret, algorithms=[JWT_ALGORITHM])
    if payload.get("type") != kind:
        raise jwt.InvalidTokenError("wrong token type")
    return payload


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


def client_ip(request: Request) -> str:
    if settings.trust_proxy_headers:
        forwarded = [p.strip() for p in request.headers.get("x-forwarded-for", "").split(",") if p.strip()]
        if forwarded:
            hops = settings.trusted_proxy_hops
            return forwarded[-hops] if len(forwarded) >= hops else forwarded[0]
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip.strip()
    return request.client.host if request.client else "unknown"


def hash_ip(ip: str) -> str:
    """Keyed, day-rotated hash. Raw IP addresses are never stored."""
    message = f"{date.today().isoformat()}:{ip}".encode("utf-8")
    return hmac.new(settings.ip_hash_secret.encode("utf-8"), message, hashlib.sha256).hexdigest()[:32]


def request_ip_hash(request: Request) -> str:
    return hash_ip(client_ip(request))
