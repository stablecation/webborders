"""Server-side, authoritative classification of a single measurement. Agent claims are never trusted blindly."""
from typing import Optional

from webborders.adapters.base import Target
from webborders.models import MeasurementIn

OK = "ok"
PARTIAL = "partial"
FAILED = "failed"


def classify(m: MeasurementIn, target: Target, slow_threshold_ms: int) -> tuple[str, Optional[str], Optional[str]]:
    """Return (outcome, failure_stage, failure_reason)."""
    if not m.dns.ok:
        return FAILED, "dns", m.dns.error or "other"
    for stage in ("tcp", "tls", "http"):
        phase = getattr(m, stage)
        if phase is None or not phase.ok:
            return FAILED, stage, (phase.error if phase else None) or "other"
    if m.http.status_code not in target.expected_status:
        return PARTIAL, "http", "unexpected_status"
    if target.body_marker and m.http.marker_found is not True:
        return PARTIAL, "http", "unexpected_content"
    if m.total_ms > slow_threshold_ms:
        return PARTIAL, "performance", "slow_response"
    return OK, None, None
