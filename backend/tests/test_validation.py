from datetime import timedelta

import pytest

from webborders.adapters.base import Target
from webborders.adapters.registry import load_adapters
from webborders.classification import classify
from webborders.models import MeasurementIn
from webborders.timeutil import utcnow
from webborders.validation import ValidationContext, collect_flags, run_validators

TARGET = Target(id="portal", url="https://www.wikipedia.org/", expected_status=(200,), body_marker="Wikipedia")


def make(**overrides):
    data = {
        "client_measurement_id": "0b0f6a4e-2f8e-4d55-9a53-7a1f0f4f1b11",
        "service_slug": "wikipedia",
        "target_id": "portal",
        "started_at": utcnow().isoformat(),
        "dns": {"ok": True, "duration_ms": 10, "addresses": ["208.80.154.224"]},
        "tcp": {"ok": True, "duration_ms": 20, "address": "208.80.154.224", "port": 443},
        "tls": {"ok": True, "duration_ms": 30, "version": "TLSv1.3"},
        "http": {"ok": True, "duration_ms": 40, "status_code": 200, "marker_found": True},
        "total_ms": 110,
    }
    data.update(overrides)
    return MeasurementIn.model_validate(data)


def ctx():
    adapters = load_adapters()
    return ValidationContext(now=utcnow(), adapters=adapters, active_slugs=set(adapters))


def test_classification_outcomes():
    assert classify(make(), TARGET, 5000) == ("ok", None, None)
    assert classify(make(http={"ok": True, "duration_ms": 40, "status_code": 503}), TARGET, 5000) == ("partial", "http", "unexpected_status")
    assert classify(make(http={"ok": True, "duration_ms": 40, "status_code": 200, "marker_found": False}), TARGET, 5000)[2] == "unexpected_content"
    assert classify(make(total_ms=9000), TARGET, 5000) == ("partial", "performance", "slow_response")
    failed_dns = make(dns={"ok": False, "duration_ms": 5, "error": "nxdomain"}, tcp=None, tls=None, http=None, total_ms=5)
    assert classify(failed_dns, TARGET, 5000) == ("failed", "dns", "nxdomain")
    failed_tcp = make(tcp={"ok": False, "duration_ms": 5, "error": "reset"}, tls=None, http=None)
    assert classify(failed_tcp, TARGET, 5000) == ("failed", "tcp", "reset")


def test_valid_measurement_passes_all_validators():
    assert run_validators(make(), ctx()) is None


@pytest.mark.parametrize("overrides,reason", [
    ({"service_slug": "not-a-service"}, "unknown_service"),
    ({"target_id": "nope"}, "unknown_target"),
    ({"started_at": (utcnow() + timedelta(hours=1)).isoformat()}, "timestamp_in_future"),
    ({"started_at": (utcnow() - timedelta(days=3)).isoformat()}, "timestamp_too_old"),
    ({"tcp": None}, "inconsistent_phases"),
    ({"tcp": {"ok": False, "duration_ms": 1, "error": "reset"}}, "inconsistent_phases"),
    ({"dns": {"ok": False, "duration_ms": 1}, "tcp": None, "tls": None, "http": None}, "inconsistent_phases"),
    ({"total_ms": 1, "http": {"ok": True, "duration_ms": 400, "status_code": 200, "marker_found": True}}, "implausible_duration"),
    ({"http": {"ok": True, "duration_ms": 40}}, "missing_status_code"),
])
def test_invalid_measurements_are_rejected(overrides, reason):
    assert run_validators(make(**overrides), ctx()) == reason


def test_schema_rejects_unknown_fields_and_naive_timestamps():
    with pytest.raises(ValueError):
        make(extra_field=1)
    with pytest.raises(ValueError):
        make(started_at="2026-01-01T00:00:00")
    with pytest.raises(ValueError):
        make(dns={"ok": True, "duration_ms": 1, "addresses": ["not-an-ip"]})


def test_private_dns_answer_is_flagged():
    m = make(dns={"ok": False, "duration_ms": 1, "addresses": ["10.0.0.1"], "private_answer": True, "error": "private_address"},
             tcp=None, tls=None, http=None, total_ms=2)
    assert "dns_private_answer" in collect_flags(m)
