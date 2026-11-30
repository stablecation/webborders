from webborders_agent import runner
from webborders_agent.checks.base import Check
from webborders_agent.location import parse_trace


class FakeCheck(Check):
    def __init__(self, name, result):
        self.name = name
        self.result = result

    def run(self, ctx):
        return dict(self.result)


TARGET = {"service_slug": "wikipedia", "target_id": "portal", "url": "https://www.wikipedia.org/", "method": "GET", "body_marker": "Wikipedia"}


def test_chain_stops_at_first_failure():
    chain = [
        FakeCheck("dns", {"ok": True, "duration_ms": 1.0, "addresses": ["1.1.1.1"], "private_answer": False, "error": None}),
        FakeCheck("tcp", {"ok": False, "duration_ms": 2.0, "error": "reset"}),
        FakeCheck("tls", {"ok": True, "duration_ms": 3.0, "error": None}),
    ]
    m = runner.measure_target(TARGET, chain=chain)
    assert m["dns"]["ok"] and m["tcp"]["error"] == "reset"
    assert "tls" not in m and "http" not in m
    assert m["service_slug"] == "wikipedia" and len(m["client_measurement_id"]) == 36
    assert runner.summarize(m) == "tcp failed (reset)"


def test_unsafe_target_is_never_measured():
    assert runner.measure_target({**TARGET, "url": "https://10.0.0.1/"}) is None
    assert runner.run_all([{**TARGET, "url": "http://example.org/"}]) == []


def test_summary_of_successful_measurement():
    m = {"dns": {"ok": True}, "tcp": {"ok": True}, "tls": {"ok": True}, "http": {"ok": True, "status_code": 204, "marker_found": None}}
    assert runner.summarize(m) == "HTTP 204"


def test_trace_parsing_keeps_only_country():
    assert parse_trace("fl=1\nip=203.0.113.9\nloc=de\ncolo=FRA\n") == {"country": "DE"}
    assert parse_trace("loc=XX\n") == {}
