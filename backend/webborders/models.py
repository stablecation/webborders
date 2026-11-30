import ipaddress
import re
from datetime import datetime, timedelta
from typing import Annotated, Literal, Optional

from bson import ObjectId
from pydantic import BaseModel, BeforeValidator, ConfigDict, EmailStr, Field, field_validator

from webborders.geo import country_name, is_country
from webborders.timeutil import iso, utcnow

SLUG_PATTERN = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"
UUID_PATTERN = r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
NETWORK_TYPES = ("residential", "mobile", "education", "business", "datacenter", "other")
NetworkType = Literal["residential", "mobile", "education", "business", "datacenter", "other"]
Vantage = Literal["community", "datacenter"]
ErrorCode = Literal[
    "timeout", "nxdomain", "no_answer", "servfail", "refused", "reset", "unreachable",
    "cert_invalid", "cert_expired", "hostname_mismatch", "handshake_failed", "protocol_error",
    "private_address", "unsafe_redirect", "too_many_redirects", "other",
]


def _coerce_object_id(value):
    return str(value) if isinstance(value, ObjectId) else value


PyObjectId = Annotated[str, BeforeValidator(_coerce_object_id)]


class BaseDocument(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore")
    id: PyObjectId = Field(alias="_id")

    @classmethod
    def from_mongo(cls, doc: dict):
        return cls.model_validate(doc)

    def to_mongo(self) -> dict:
        return self.model_dump(by_alias=True)


class UserDoc(BaseDocument):
    email: str
    role: Literal["admin", "contributor"]
    github_login: Optional[str] = None
    password_hash: Optional[str] = None
    created_at: datetime

    def public(self) -> dict:
        return {"id": self.id, "email": self.email, "github_login": self.github_login, "role": self.role, "created_at": iso(self.created_at)}


class SessionDoc(BaseDocument):
    user_id: str
    created_at: datetime
    expires_at: datetime
    revoked_at: Optional[datetime] = None


def _round_hour(value: Optional[datetime]) -> Optional[str]:
    if value is None:
        return None
    return iso(value.replace(minute=0, second=0, microsecond=0))


class AgentDoc(BaseDocument):
    public_id: str
    owner_id: Optional[str] = None
    kind: Literal["volunteer", "reference"]
    label: str = ""
    country: str
    network_type: str
    vantage: Vantage
    asn: Optional[int] = None
    key_prefix: Optional[str] = None
    key_hash: Optional[str] = None
    status: Literal["active", "revoked", "suspended"]
    trust: Literal["probation", "established", "reference"]
    created_at: datetime
    last_seen_at: Optional[datetime] = None
    accepted_count: int = 0
    rejected_count: int = 0
    location_source: str = "self_declared"
    suspended_reason: Optional[str] = None

    def is_online(self) -> bool:
        return self.last_seen_at is not None and self.last_seen_at >= utcnow() - timedelta(hours=24)

    def public_view(self) -> dict:
        """Pseudonymous view: no owner, label, key material, ASN or exact timestamps."""
        return {
            "public_id": self.public_id,
            "kind": self.kind,
            "country": self.country,
            "country_name": country_name(self.country),
            "network_type": self.network_type,
            "vantage": self.vantage,
            "trust": self.trust,
            "status": self.status,
            "online": self.is_online(),
            "first_seen": self.created_at.date().isoformat(),
            "last_seen_hour": _round_hour(self.last_seen_at),
            "accepted_count": self.accepted_count,
            "location_source": self.location_source,
        }

    def owner_view(self) -> dict:
        return {
            **self.public_view(),
            "label": self.label,
            "asn": self.asn,
            "key_hint": f"wbk_{self.key_prefix}_…" if self.key_prefix else None,
            "created_at": iso(self.created_at),
            "last_seen_at": iso(self.last_seen_at),
            "rejected_count": self.rejected_count,
            "suspended_reason": self.suspended_reason,
        }


class WebhookDoc(BaseDocument):
    user_id: str
    url: str
    description: str = ""
    service_slugs: list[str] = []
    countries: list[str] = []
    vantages: list[str] = []
    secret: str
    active: bool = True
    created_at: datetime
    failure_count: int = 0
    last_delivery_at: Optional[datetime] = None
    last_status: Optional[str] = None

    def owner_view(self) -> dict:
        return {
            "id": self.id,
            "url": self.url,
            "description": self.description,
            "service_slugs": self.service_slugs,
            "countries": self.countries,
            "vantages": self.vantages,
            "active": self.active,
            "created_at": iso(self.created_at),
            "failure_count": self.failure_count,
            "last_delivery_at": iso(self.last_delivery_at),
            "last_status": self.last_status,
            "secret_hint": self.secret[:10] + "…",
        }


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class AgentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    label: str = Field(min_length=1, max_length=60)
    country: str = Field(min_length=2, max_length=2)
    network_type: NetworkType
    asn: Optional[int] = Field(default=None, ge=1, le=4294967295)

    @field_validator("label")
    @classmethod
    def _label(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("label must not be blank")
        return value

    @field_validator("country")
    @classmethod
    def _country(cls, value: str) -> str:
        value = value.upper()
        if not is_country(value):
            raise ValueError("unknown ISO 3166-1 alpha-2 country code")
        return value


class WebhookCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: str = Field(min_length=8, max_length=512)
    description: str = Field(default="", max_length=80)
    service_slugs: list[Annotated[str, Field(pattern=SLUG_PATTERN, max_length=64)]] = Field(default_factory=list, max_length=20)
    countries: list[Annotated[str, Field(min_length=2, max_length=2)]] = Field(default_factory=list, max_length=50)
    vantages: list[Vantage] = Field(default_factory=list, max_length=2)

    @field_validator("countries")
    @classmethod
    def _countries(cls, values: list[str]) -> list[str]:
        out = [v.upper() for v in values]
        bad = [v for v in out if not is_country(v)]
        if bad:
            raise ValueError(f"unknown country codes: {', '.join(bad)}")
        return sorted(set(out))


class SuspendIn(BaseModel):
    reason: str = Field(default="", max_length=200)


class ServiceToggleIn(BaseModel):
    active: bool


class _Phase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ok: bool
    duration_ms: float = Field(ge=0, le=120_000)
    error: Optional[ErrorCode] = None


class DNSPhase(_Phase):
    addresses: list[str] = Field(default_factory=list, max_length=16)
    private_answer: bool = False

    @field_validator("addresses")
    @classmethod
    def _addresses(cls, values: list[str]) -> list[str]:
        for value in values:
            ipaddress.ip_address(value.split("%")[0])
        return values


class TCPPhase(_Phase):
    address: Optional[str] = Field(default=None, max_length=64)
    port: Optional[int] = Field(default=None, ge=1, le=65535)


class TLSPhase(_Phase):
    version: Optional[str] = Field(default=None, max_length=16)
    cipher: Optional[str] = Field(default=None, max_length=64)
    cert_subject: Optional[str] = Field(default=None, max_length=256)
    cert_issuer: Optional[str] = Field(default=None, max_length=256)
    cert_not_after: Optional[str] = Field(default=None, max_length=40)


class HTTPPhase(_Phase):
    status_code: Optional[int] = Field(default=None, ge=100, le=599)
    ttfb_ms: Optional[float] = Field(default=None, ge=0, le=120_000)
    body_bytes: int = Field(default=0, ge=0, le=10_485_760)
    body_truncated: bool = False
    body_sha256: Optional[str] = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    marker_found: Optional[bool] = None
    redirect_host: Optional[str] = Field(default=None, max_length=255)
    redirects: list[Annotated[str, Field(max_length=255)]] = Field(default_factory=list, max_length=3)


class MeasurementIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    client_measurement_id: str = Field(pattern=UUID_PATTERN)
    service_slug: str = Field(pattern=SLUG_PATTERN, max_length=64)
    target_id: str = Field(pattern=SLUG_PATTERN, max_length=64)
    started_at: datetime
    dns: DNSPhase
    tcp: Optional[TCPPhase] = None
    tls: Optional[TLSPhase] = None
    http: Optional[HTTPPhase] = None
    total_ms: float = Field(ge=0, le=120_000)

    @field_validator("started_at")
    @classmethod
    def _aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("started_at must include a timezone offset")
        return value


class SubmissionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    agent_version: str = Field(pattern=r"^[0-9A-Za-z.+\-]{1,32}$")
    measurements: list[MeasurementIn] = Field(min_length=1, max_length=50)


def is_slug(value: str) -> bool:
    return bool(re.match(SLUG_PATTERN, value or ""))
