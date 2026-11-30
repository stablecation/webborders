"""Service adapter contract. One adapter = one file in webborders/adapters/services/."""
from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urlsplit

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
CATEGORIES = (
    "reference", "developer", "search", "video", "messaging", "infrastructure",
    "maps", "news", "social", "government", "finance", "education", "other",
)
KINDS = ("website", "api", "infrastructure")
BLOCKED_SUFFIXES = (
    ".local", ".localhost", ".internal", ".lan", ".home.arpa", ".corp", ".intranet",
    ".test", ".example", ".invalid",
)
MAX_BODY_BYTES = 1_048_576


def _host_errors(url: str, label: str) -> list[str]:
    parts = urlsplit(url)
    errors = []
    if parts.scheme != "https":
        errors.append(f"{label}: url must use https")
    if parts.username or parts.password:
        errors.append(f"{label}: url must not contain credentials")
    host = (parts.hostname or "").lower()
    try:
        ipaddress.ip_address(host)
        errors.append(f"{label}: IP literal hosts are not allowed")
    except ValueError:
        pass
    if not host or "." not in host or host == "localhost" or host.endswith(BLOCKED_SUFFIXES):
        errors.append(f"{label}: host must be a public domain name")
    try:
        if parts.port not in (None, 443):
            errors.append(f"{label}: only port 443 is allowed")
    except ValueError:
        errors.append(f"{label}: invalid port")
    return errors


@dataclass(frozen=True)
class Target:
    """A single approved public endpoint that agents may measure."""

    id: str
    url: str
    description: str = ""
    method: str = "GET"
    expected_status: tuple[int, ...] = (200,)
    body_marker: Optional[str] = None
    max_body_bytes: int = 262_144
    allow_redirect_hosts: tuple[str, ...] = ()

    @property
    def host(self) -> str:
        return (urlsplit(self.url).hostname or "").lower()

    def errors(self) -> list[str]:
        label = f"target '{self.id}'"
        errors = [] if SLUG_RE.match(self.id) else [f"{label}: id must be a lowercase slug"]
        errors += _host_errors(self.url, label)
        if self.method not in ("GET", "HEAD"):
            errors.append(f"{label}: method must be GET or HEAD")
        if not self.expected_status or any(not 100 <= s <= 599 for s in self.expected_status):
            errors.append(f"{label}: expected_status must list HTTP status codes")
        if self.body_marker is not None:
            if self.method == "HEAD":
                errors.append(f"{label}: body_marker requires GET")
            if not 1 <= len(self.body_marker) <= 128:
                errors.append(f"{label}: body_marker must be 1-128 characters")
        if not 0 < self.max_body_bytes <= MAX_BODY_BYTES:
            errors.append(f"{label}: max_body_bytes must be between 1 and {MAX_BODY_BYTES}")
        for host in self.allow_redirect_hosts:
            errors += _host_errors(f"https://{host}/", f"{label} redirect host '{host}'")
        return errors

    def to_task(self, service_slug: str) -> dict:
        return {
            "service_slug": service_slug,
            "target_id": self.id,
            "url": self.url,
            "method": self.method,
            "expected_status": list(self.expected_status),
            "body_marker": self.body_marker,
            "max_body_bytes": self.max_body_bytes,
            "allow_redirect_hosts": list(self.allow_redirect_hosts),
        }


@dataclass(frozen=True)
class ServiceAdapter:
    slug: str
    name: str
    category: str
    description: str
    homepage: str
    targets: tuple[Target, ...]
    kind: str = "website"
    tags: tuple[str, ...] = ()
    maintainers: tuple[str, ...] = ()
    notes: str = ""
    source_file: str = field(default="", compare=False)

    def target(self, target_id: str) -> Optional[Target]:
        return next((t for t in self.targets if t.id == target_id), None)

    def errors(self) -> list[str]:
        errors = []
        if not SLUG_RE.match(self.slug) or len(self.slug) > 64:
            errors.append("slug must be a lowercase slug of at most 64 characters")
        if not 2 <= len(self.name) <= 80:
            errors.append("name must be 2-80 characters")
        if self.category not in CATEGORIES:
            errors.append(f"category must be one of {', '.join(CATEGORIES)}")
        if self.kind not in KINDS:
            errors.append(f"kind must be one of {', '.join(KINDS)}")
        if not 10 <= len(self.description) <= 280:
            errors.append("description must be 10-280 characters")
        errors += _host_errors(self.homepage, "homepage")
        if not 1 <= len(self.targets) <= 5:
            errors.append("an adapter needs 1-5 targets")
        ids = [t.id for t in self.targets]
        if len(ids) != len(set(ids)):
            errors.append("target ids must be unique")
        for target in self.targets:
            errors += target.errors()
        return [f"{self.slug}: {e}" for e in errors]

    def to_dict(self) -> dict:
        return {
            "slug": self.slug,
            "name": self.name,
            "category": self.category,
            "kind": self.kind,
            "description": self.description,
            "homepage": self.homepage,
            "tags": list(self.tags),
            "maintainers": list(self.maintainers),
            "notes": self.notes,
            "source_file": self.source_file,
            "targets": [
                {
                    "id": t.id,
                    "url": t.url,
                    "description": t.description,
                    "method": t.method,
                    "expected_status": list(t.expected_status),
                    "body_marker": t.body_marker,
                    "allow_redirect_hosts": list(t.allow_redirect_hosts),
                }
                for t in self.targets
            ],
        }
