"""Pluggable validation pipeline for untrusted measurements.

Add a validator by subclassing Validator, giving it a unique `name`, and appending an instance to VALIDATORS.
`check` returns a rejection reason (short snake_case string) or None.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional

from webborders.adapters.base import ServiceAdapter
from webborders.config import settings
from webborders.models import MeasurementIn


@dataclass
class ValidationContext:
    now: datetime
    adapters: dict[str, ServiceAdapter]
    active_slugs: set[str]
    timeout_seconds: int = field(default_factory=lambda: settings.agent_timeout_seconds)


class Validator:
    name = "base"
    description = ""

    def check(self, m: MeasurementIn, ctx: ValidationContext) -> Optional[str]:
        raise NotImplementedError


class ApprovedTarget(Validator):
    name = "approved_target"
    description = "Service and target must exist in the reviewed adapter registry and be enabled."

    def check(self, m, ctx):
        adapter = ctx.adapters.get(m.service_slug)
        if adapter is None or m.service_slug not in ctx.active_slugs:
            return "unknown_service"
        if adapter.target(m.target_id) is None:
            return "unknown_target"
        return None


class TimestampWindow(Validator):
    name = "timestamp_window"
    description = "Measurements must not be from the future or older than the accepted age."

    def check(self, m, ctx):
        if m.started_at > ctx.now + timedelta(seconds=settings.max_clock_skew_seconds):
            return "timestamp_in_future"
        if m.started_at < ctx.now - timedelta(hours=settings.max_measurement_age_hours):
            return "timestamp_too_old"
        return None


class PhaseConsistency(Validator):
    name = "phase_consistency"
    description = "Phases run strictly in order DNS → TCP → TLS → HTTP and stop at the first failure."

    def check(self, m, ctx):
        chain = [m.dns, m.tcp, m.tls, m.http]
        failed_seen = False
        for index, phase in enumerate(chain):
            if failed_seen and phase is not None:
                return "inconsistent_phases"
            if phase is None:
                if not failed_seen and index > 0 and chain[index - 1] is not None and chain[index - 1].ok:
                    return "inconsistent_phases"
                failed_seen = True
                continue
            if not phase.ok:
                if phase.error is None:
                    return "inconsistent_phases"
                failed_seen = True
        if m.dns.ok and not m.dns.addresses:
            return "inconsistent_phases"
        return None


class DurationBounds(Validator):
    name = "duration_bounds"
    description = "Phase timings must be plausible for the configured timeout and consistent with the total."

    def check(self, m, ctx):
        limit_ms = ctx.timeout_seconds * 1000 * 3 + 2000
        phases = [p for p in (m.dns, m.tcp, m.tls, m.http) if p is not None]
        if any(p.duration_ms > limit_ms for p in phases):
            return "implausible_duration"
        if m.total_ms + 50 < max(p.duration_ms for p in phases):
            return "implausible_duration"
        return None


class HttpEvidence(Validator):
    name = "http_evidence"
    description = "A successful HTTP phase must report a status code."

    def check(self, m, ctx):
        if m.http is not None and m.http.ok and m.http.status_code is None:
            return "missing_status_code"
        return None


VALIDATORS: list[Validator] = [ApprovedTarget(), TimestampWindow(), PhaseConsistency(), DurationBounds(), HttpEvidence()]


def run_validators(m: MeasurementIn, ctx: ValidationContext) -> Optional[str]:
    for validator in VALIDATORS:
        reason = validator.check(m, ctx)
        if reason:
            return reason
    return None


def collect_flags(m: MeasurementIn) -> list[str]:
    """Non-rejecting observations worth surfacing in evidence views."""
    flags = []
    if m.dns.private_answer or m.dns.error == "private_address":
        flags.append("dns_private_answer")
    if m.tls is not None and not m.tls.ok and m.tls.error in ("cert_invalid", "cert_expired", "hostname_mismatch"):
        flags.append("tls_certificate_problem")
    if m.http is not None and m.http.body_truncated:
        flags.append("body_truncated")
    if m.http is not None and m.http.redirect_host:
        flags.append("redirect_not_followed")
    return flags


DESCRIPTIONS = [{"name": v.name, "description": v.description} for v in VALIDATORS] + [
    {"name": "duplicate", "description": "The same client_measurement_id from the same agent is accepted only once."},
    {"name": "too_frequent", "description": "An agent may measure each target at most once per half scheduling interval."},
    {"name": "rate_limit", "description": "Each agent has an hourly measurement budget; excess batches are refused."},
]
