import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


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
        self.trust_proxy_headers = _bool("TRUST_PROXY_HEADERS", False)
        self.trusted_proxy_hops = max(1, _int("TRUSTED_PROXY_HOPS", 1))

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


settings = Settings()
