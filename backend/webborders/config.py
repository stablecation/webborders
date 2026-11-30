import ipaddress
import os
import re
from pathlib import Path
from urllib.parse import urlsplit

REPO_ROOT = Path(__file__).resolve().parents[2]
_HOSTNAME_RE = re.compile(r"^[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?$")


def parse_trusted_proxies(raw: str) -> tuple:
    """Addresses or CIDR ranges of the reverse proxies that may supply X-Forwarded-For."""
    networks = []
    for item in (part.strip() for part in (raw or "").split(",")):
        if not item:
            continue
        try:
            network = ipaddress.ip_network(item, strict=False)
        except ValueError:
            raise ValueError(f"TRUSTED_PROXIES: {item!r} is not an IP address or CIDR range") from None
        if network.prefixlen < (8 if network.version == 4 else 16):
            raise ValueError(f"TRUSTED_PROXIES: {item!r} is too broad; list only your own reverse proxies")
        networks.append(network)
    return tuple(networks)


def parse_public_base_url(raw: str) -> str:
    """Canonical public origin (scheme://host[:port]) for absolute links. Never derived from request headers."""
    raw = raw or ""
    if not raw.strip():
        return ""
    error = ValueError("PUBLIC_BASE_URL must be an origin such as https://example.org (no path, query or credentials)")
    raw = raw.strip()
    if any(ch.isspace() or ord(ch) < 32 for ch in raw):
        raise error
    try:
        parts = urlsplit(raw)
        port = parts.port
    except ValueError:
        raise error from None
    host = (parts.hostname or "").lower()
    if parts.scheme not in ("http", "https") or parts.username or parts.password or parts.query or parts.fragment or parts.path not in ("", "/"):
        raise error
    if ":" in host:
        try:
            ipaddress.IPv6Address(host)
        except ValueError:
            raise error from None
        host = f"[{host}]"
    elif not _HOSTNAME_RE.match(host):
        raise error
    return f"{parts.scheme}://{host}" + (f":{port}" if port else "")


def _bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    return int(raw) if raw not in (None, "") else default


class Settings:
    """Runtime configuration. Secrets and connection strings have no defaults on purpose."""

    def __init__(self) -> None:
        self.mongo_url = os.environ["MONGO_URL"]
        self.db_name = os.environ["DB_NAME"]
        self.jwt_secret = os.environ["JWT_SECRET"]
        self.ip_hash_secret = os.environ["IP_HASH_SECRET"]
        self.admin_email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
        self.admin_password = os.environ.get("ADMIN_PASSWORD", "")
        self.cors_origins = [o.strip() for o in os.environ.get("CORS_ORIGINS", "").split(",") if o.strip()]
        self.cookie_secure = _bool("COOKIE_SECURE", True)
        self.trusted_proxies = parse_trusted_proxies(os.environ.get("TRUSTED_PROXIES", ""))
        self.trusted_proxy_hops = _int("TRUSTED_PROXY_HOPS", 1)
        if self.trusted_proxy_hops < 1:
            raise ValueError("TRUSTED_PROXY_HOPS must be at least 1")
        self.public_base_url = parse_public_base_url(os.environ.get("PUBLIC_BASE_URL") or os.environ.get("RENDER_EXTERNAL_URL", ""))
        self.hsts_max_age = max(0, _int("HSTS_MAX_AGE", 31536000 if self.cookie_secure else 0))
        self.hsts_include_subdomains = _bool("HSTS_INCLUDE_SUBDOMAINS", False)

        self.reference_agent_enabled = _bool("REFERENCE_AGENT_ENABLED", False)
        self.reference_agent_interval = max(300, _int("REFERENCE_AGENT_INTERVAL_SECONDS", 900))
        self.reference_agent_country = os.environ.get("REFERENCE_AGENT_COUNTRY", "auto").strip()
        self.reference_agent_label = os.environ.get("REFERENCE_AGENT_LABEL", "Datacenter reference agent").strip()

        self.status_window_hours = _int("STATUS_WINDOW_HOURS", 6)
        self.min_samples = _int("MIN_SAMPLES_FOR_STATUS", 3)
        self.min_corroborating_owners = _int("MIN_CORROBORATING_OWNERS", 2)
        self.available_ratio = 0.9
        self.unreachable_ratio = 0.8
        self.slow_threshold_ms = _int("SLOW_RESPONSE_THRESHOLD_MS", 5000)

        self.agent_interval_seconds = max(300, _int("AGENT_INTERVAL_SECONDS", 900))
        self.agent_timeout_seconds = _int("AGENT_TIMEOUT_SECONDS", 10)
        self.agent_max_measurements_per_hour = _int("AGENT_MAX_MEASUREMENTS_PER_HOUR", 120)
        self.agent_max_batch = 50
        self.max_clock_skew_seconds = 300
        self.max_measurement_age_hours = 24
        self.max_agents_per_user = _int("MAX_AGENTS_PER_USER", 3)
        self.max_webhooks_per_user = _int("MAX_WEBHOOKS_PER_USER", 5)
        self.registrations_per_ip_per_hour = _int("REGISTRATIONS_PER_IP_PER_HOUR", 5)
        self.public_rate_limit_per_minute = _int("PUBLIC_API_RATE_LIMIT_PER_MINUTE", 300)
        self.allow_http_webhooks = _bool("ALLOW_HTTP_WEBHOOKS", False)
        self.data_license = os.environ.get("DATA_LICENSE", "CC-BY-4.0")
        self.docs_root = Path(os.environ.get("DOCS_ROOT", str(REPO_ROOT)))

    def deployment_notes(self) -> list[str]:
        """Configuration states an operator should know about. Logged at start-up and shown to admins."""
        notes = []
        if not self.trusted_proxies:
            if _bool("TRUST_PROXY_HEADERS", False):
                notes.append("TRUST_PROXY_HEADERS is no longer supported and is ignored. List your reverse proxies in TRUSTED_PROXIES.")
            notes.append("TRUSTED_PROXIES is empty: X-Forwarded-For is ignored and rate limits use the connecting address. "
                         "Behind a reverse proxy this puts all visitors in one rate-limit bucket.")
        if not self.public_base_url:
            notes.append("PUBLIC_BASE_URL is not set: the RSS alert feed is disabled.")
        if not self.cookie_secure:
            notes.append("COOKIE_SECURE is false: session cookies are also sent over plain HTTP. Use this only for local development.")
        elif self.hsts_max_age == 0:
            notes.append("HSTS_MAX_AGE is 0: Strict-Transport-Security is not sent.")
        return notes


settings = Settings()
