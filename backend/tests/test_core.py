import pytest

from webborders.aggregation import derive, overview_status
from webborders.exports import EXPORT_FORMATS
from webborders.net_safety import UnsafeURL, check_public_url, is_public_ip, post_json
from webborders.security import hash_ip, new_agent_key, parse_agent_key, keys_match, sign_payload


def row(samples, ok, partial, failed, owners=1):
    return {"samples": samples, "ok": ok, "partial": partial, "failed": failed, "owners": owners, "country": "DE"}


def test_status_derivation_thresholds():
    assert derive(row(2, 2, 0, 0))["status"] == "insufficient_data"
    assert derive(row(10, 9, 1, 0))["status"] == "available"
    assert derive(row(10, 1, 0, 9))["status"] == "unreachable"
    assert derive(row(10, 5, 2, 3))["status"] == "partial"
    assert derive(row(10, 10, 0, 0, owners=1))["confidence"] == "single_vantage"
    assert derive(row(10, 10, 0, 0, owners=2))["confidence"] == "corroborated"


def test_overview_status():
    assert overview_status([]) == "insufficient_data"
    assert overview_status(["insufficient_data"]) == "insufficient_data"
    assert overview_status(["available", "available"]) == "available"
    assert overview_status(["unreachable", "insufficient_data"]) == "unreachable"
    assert overview_status(["available", "unreachable"]) == "partial"


@pytest.mark.parametrize("url", [
    "http://hooks.example.com/x", "https://127.0.0.1/x", "https://localhost/x", "https://user:pw@hooks.example.com/",
    "https://metadata.google.internal/", "https://kubernetes.default.svc/", "https://hooks.example.com:22/", "file:///etc/passwd",
])
def test_webhook_urls_are_validated(url):
    with pytest.raises(UnsafeURL):
        check_public_url(url)


def test_metadata_and_private_ips_are_not_public():
    for ip in ("169.254.169.254", "10.1.2.3", "::1", "fd00::1", "100.64.1.1"):
        assert not is_public_ip(ip)


def test_post_json_refuses_unsafe_destinations_without_connecting():
    status, error = post_json("https://localhost/hook", b"{}", {})
    assert status is None and error.startswith("unsafe_url")


def test_agent_keys_are_hashed_and_parsed():
    key, prefix, key_hash = new_agent_key()
    assert parse_agent_key(key) == prefix and key_hash != key
    assert keys_match(key, key_hash) and not keys_match(key + "x", key_hash)
    assert parse_agent_key("wbk_bad") is None


def test_ip_hash_is_keyed_and_not_reversible():
    hashed = hash_ip("203.0.113.7")
    assert "203.0.113.7" not in hashed and len(hashed) == 32 and hashed == hash_ip("203.0.113.7")


def test_webhook_signature_is_deterministic():
    assert sign_payload("s", "1", b"{}") == sign_payload("s", "1", b"{}") != sign_payload("s", "2", b"{}")


def test_export_formats_render():
    rows = [{"period_start": "2026-01-01T00:00:00Z", "service_slug": "github", "country": "DE", "samples": 3, "ok_ratio": None}]
    csv_text = EXPORT_FORMATS["csv"].render(rows, {})
    assert csv_text.splitlines()[0].startswith("period_start,granularity,service_slug")
    assert "github,DE" in csv_text
    assert '"rows"' in EXPORT_FORMATS["json"].render(rows, {"source": "WebBorders"})
