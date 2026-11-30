"""Regression tests for the security audit: SEC-001 (proxy trust), SEC-002 (session revocation), account
enumeration, browser security headers, ASN privacy and RSS link origin."""
import logging
import os
import uuid
from datetime import timedelta

import jwt
import pytest
from pymongo import MongoClient
from starlette.requests import Request

from tests.conftest import PASSWORD, WEB, sign_up
from tests.test_api import measurement, submit
from webborders import database, security, sessions
from webborders.config import parse_public_base_url, parse_trusted_proxies, settings
from webborders.http_security import API_CSP
from webborders.security import request_client, resolve_client_ip, server_rewrote_peer
from webborders.timeutil import utcnow

PROXIES = parse_trusted_proxies("10.0.0.0/8, 192.0.2.10")
FORGED = "203.0.113.250"


@pytest.fixture(scope="module")
def db():
    connection = MongoClient(os.environ["MONGO_URL"], tz_aware=True)
    yield connection[os.environ["DB_NAME"]]
    connection.close()


def login(client, email, password=PASSWORD):
    return client.post("/api/auth/login", json={"email": email, "password": password}, headers=WEB)


def me_status(client, access_token):
    client.cookies.clear()
    return client.get("/api/auth/me", headers={"Authorization": f"Bearer {access_token}"}).status_code


def refresh_status(client, refresh_token):
    client.cookies.clear()
    return client.post("/api/auth/refresh", headers={**WEB, "Cookie": f"refresh_token={refresh_token}"}).status_code


# ---------- SEC-001: forwarded client addresses ----------
@pytest.mark.parametrize("peer, forwarded, hops, expected, source", [
    ("198.51.100.7", FORGED, 1, "198.51.100.7", "peer"),
    ("10.1.2.3", "198.51.100.7", 1, "198.51.100.7", "forwarded"),
    ("10.1.2.3", f"{FORGED}, 198.51.100.7", 1, "198.51.100.7", "forwarded"),
    ("10.1.2.3", f"{FORGED}, 198.51.100.7, 172.70.1.1", 2, "198.51.100.7", "forwarded"),
    ("192.0.2.10", "198.51.100.7", 1, "198.51.100.7", "forwarded"),
    ("192.0.2.11", FORGED, 1, "192.0.2.11", "peer"),
    ("10.1.2.3", FORGED, 3, "10.1.2.3", "peer"),
    ("10.1.2.3", "", 1, "10.1.2.3", "peer"),
    ("10.1.2.3", "not-an-address", 1, "10.1.2.3", "peer"),
    ("10.1.2.3", "198.51.100.7, garbage", 2, "10.1.2.3", "peer"),
    ("10.1.2.3", "198.51.100.7:51234", 1, "198.51.100.7", "forwarded"),
    ("10.1.2.3", "[2001:db8::1]:443", 1, "2001:db8::1", "forwarded"),
    ("::ffff:10.1.2.3", "198.51.100.7", 1, "198.51.100.7", "forwarded"),
    ("testclient", FORGED, 1, "testclient", "peer"),
    (None, FORGED, 1, "unknown", "peer"),
])
def test_forwarded_address_is_used_only_when_a_trusted_proxy_wrote_it(peer, forwarded, hops, expected, source):
    client = resolve_client_ip(peer, forwarded, PROXIES, hops)
    assert (client.ip, client.source) == (expected, source)


def test_forwarded_headers_are_ignored_without_trusted_proxies():
    assert resolve_client_ip("10.1.2.3", FORGED, (), 1).ip == "10.1.2.3"
    assert parse_trusted_proxies("") == () and parse_trusted_proxies(" , ") == ()


def test_address_rewritten_by_the_asgi_server_is_never_believed(caplog, monkeypatch):
    monkeypatch.setattr(security, "_logged_reasons", set())
    monkeypatch.setattr(settings, "trusted_proxies", PROXIES)
    caplog.set_level(logging.WARNING, logger="webborders.security")

    def request(client, forwarded=FORGED):
        return Request({"type": "http", "headers": [(b"x-forwarded-for", forwarded.encode())], "client": client})

    assert server_rewrote_peer(request((FORGED, 0))) is True
    assert server_rewrote_peer(request(("198.51.100.7", 51234))) is False
    assert server_rewrote_peer(request(None)) is False
    for rewritten in ((FORGED, 0), ("10.1.2.3", 0), (None, 0)):
        client = request_client(request(rewritten))
        assert (client.ip, client.source) == ("unverified", "peer")
    assert request_client(request(("198.51.100.7", 51234))).ip == "198.51.100.7"
    assert request_client(request(("10.1.2.3", 51234), "198.51.100.9")).ip == "198.51.100.9"
    assert any("--no-proxy-headers" in record.getMessage() for record in caplog.records)


@pytest.mark.parametrize("raw", ["0.0.0.0/0", "::/0", "8.0.0.0/5", "2000::/3", "proxy.internal", "10.0.0.0/33", "10.0.0.1;drop"])
def test_unsafe_trusted_proxy_configuration_is_rejected(raw):
    with pytest.raises(ValueError):
        parse_trusted_proxies(raw)


def test_forged_forwarded_headers_do_not_reset_rate_limits(client, monkeypatch):
    monkeypatch.setattr(settings, "public_rate_limit_per_minute", 3)
    codes = [client.get("/api/v1/export/formats", headers={"X-Forwarded-For": f"203.0.113.{i}", "X-Real-IP": f"203.0.113.{i}"}).status_code
             for i in range(8)]
    assert 429 in codes


def test_deployment_check_reports_a_forged_header_as_ignored(client):
    client.cookies.clear()
    assert client.get("/api/v1/admin/deployment-check").status_code == 401
    sign_up(client)
    assert client.get("/api/v1/admin/deployment-check").status_code == 403
    client.post("/api/auth/logout", headers=WEB)
    assert login(client, "admin@example.org", "pytest-admin-password").status_code == 200
    report = client.get("/api/v1/admin/deployment-check", headers={"X-Forwarded-For": FORGED, "X-Real-IP": FORGED}).json()
    assert report["client"]["source"] == "peer" and report["client"]["resolved"] != FORGED and report["client"]["spoofable"] is False
    assert report["config"]["trusted_proxies"] == [] and report["config"]["public_base_url"] == "https://webborders.test"
    client.post("/api/auth/logout", headers=WEB)


# ---------- SEC-002: server-side session revocation ----------
def test_logout_revokes_the_session_on_the_server(client):
    sign_up(client)
    access, refresh = client.cookies["access_token"], client.cookies["refresh_token"]
    assert client.get("/api/auth/me").status_code == 200
    logout = client.post("/api/auth/logout", headers=WEB)
    assert logout.status_code == 200 and "access_token" not in client.cookies
    assert me_status(client, access) == 401
    assert refresh_status(client, refresh) == 401
    client.cookies.clear()
    assert client.get("/api/v1/me/agents", headers={"Authorization": f"Bearer {access}"}).status_code == 401


def test_logout_with_only_the_refresh_cookie_still_revokes(client):
    sign_up(client)
    access, refresh = client.cookies["access_token"], client.cookies["refresh_token"]
    client.cookies.clear()
    assert client.post("/api/auth/logout", headers={**WEB, "Cookie": f"refresh_token={refresh}"}).status_code == 200
    assert me_status(client, access) == 401 and refresh_status(client, refresh) == 401


def test_logout_ends_only_its_own_session(client):
    email = sign_up(client)
    first = client.cookies["access_token"]
    client.cookies.clear()
    assert login(client, email).status_code == 200
    second = client.cookies["access_token"]
    client.post("/api/auth/logout", headers=WEB)
    assert me_status(client, second) == 401
    assert me_status(client, first) == 200


def test_refresh_issues_tokens_for_the_same_live_session(client):
    sign_up(client)
    old_access = client.cookies["access_token"]
    refreshed = client.post("/api/auth/refresh", headers=WEB)
    assert refreshed.status_code == 200
    new_access = refreshed.cookies["access_token"]
    claims = [jwt.decode(token, options={"verify_signature": False}) for token in (old_access, new_access)]
    assert claims[0]["sid"] == claims[1]["sid"] and claims[0]["jti"] != claims[1]["jti"]
    client.post("/api/auth/logout", headers=WEB)
    assert me_status(client, new_access) == 401


def test_expired_sessions_and_tokens_without_a_session_are_rejected(client, db):
    sign_up(client)
    access = client.cookies["access_token"]
    claims = jwt.decode(access, options={"verify_signature": False})
    db.sessions.update_one({"_id": claims["sid"]}, {"$set": {"expires_at": utcnow() - timedelta(seconds=1)}})
    assert me_status(client, access) == 401
    for extra in ({}, {"sid": "no-such-session"}):
        forged = jwt.encode({"sub": claims["sub"], "type": "access", "exp": utcnow() + timedelta(hours=1), **extra},
                            settings.jwt_secret, algorithm="HS256")
        assert me_status(client, forged) == 401


def test_logout_and_refresh_require_the_web_client_header(client):
    sign_up(client)
    access = client.cookies["access_token"]
    assert client.post("/api/auth/logout").status_code == 403
    assert client.post("/api/auth/refresh").status_code == 403
    assert client.get("/api/auth/me").status_code == 200
    client.post("/api/auth/logout", headers=WEB)
    assert me_status(client, access) == 401


def test_session_lifetime_is_sliding_but_capped():
    now = utcnow()
    assert sessions.expiry(now, now) == now + sessions.SESSION_IDLE_TTL
    old = now - sessions.SESSION_MAX_AGE + timedelta(hours=1)
    assert sessions.expiry(old, now) == old + sessions.SESSION_MAX_AGE


# ---------- Account enumeration ----------
def test_registration_does_not_reveal_whether_an_account_exists(client):
    client.cookies.clear()
    email = f"enum-{uuid.uuid4().hex[:8]}@example.org"
    new = client.post("/api/auth/register", json={"email": email, "password": PASSWORD}, headers=WEB)
    again = client.post("/api/auth/register", json={"email": email.upper(), "password": "attacker-password-1"}, headers=WEB)
    admin = client.post("/api/auth/register", json={"email": "admin@example.org", "password": "attacker-password-1"}, headers=WEB)
    for response in (new, again, admin):
        assert response.status_code == 202 and response.json() == new.json()
        assert "set-cookie" not in response.headers
    assert login(client, email, "attacker-password-1").status_code == 401
    assert login(client, email).status_code == 200
    assert login(client, "admin@example.org", "attacker-password-1").status_code == 401
    assert login(client, "admin@example.org", "pytest-admin-password").json()["role"] == "admin"
    client.post("/api/auth/logout", headers=WEB)


def test_login_failures_are_identical_for_unknown_and_existing_accounts(client):
    client.cookies.clear()
    email = sign_up(client)
    client.post("/api/auth/logout", headers=WEB)
    wrong_password = login(client, email, "wrong-password-1")
    unknown = login(client, f"nobody-{uuid.uuid4().hex[:8]}@example.org", "wrong-password-1")
    assert wrong_password.status_code == unknown.status_code == 401
    assert wrong_password.json() == unknown.json() == {"detail": "Invalid email or password"}
    assert "set-cookie" not in wrong_password.headers and "set-cookie" not in unknown.headers


# ---------- Browser security headers ----------
@pytest.mark.parametrize("method, path, status", [
    ("get", "/api/v1/health", 200), ("get", "/api/v1/services/nope", 404), ("get", "/api/auth/me", 401),
    ("post", "/api/auth/login", 403), ("get", "/api/not-a-route", 404), ("get", "/api/v1/alerts/rss", 200),
])
def test_every_response_carries_security_headers(client, method, path, status):
    client.cookies.clear()
    response = getattr(client, method)(path)
    assert response.status_code == status
    assert response.headers["content-security-policy"] == API_CSP
    assert "default-src 'none'" in API_CSP and "frame-ancestors 'none'" in API_CSP
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert response.headers["x-frame-options"] == "DENY"
    assert "strict-transport-security" not in response.headers


def test_early_rejections_and_preflights_carry_security_headers(client):
    too_large = client.post("/api/auth/login", content=b"x" * 1_100_000, headers=WEB)
    preflight = client.options("/api/auth/login", headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST"})
    assert too_large.status_code == 413 and preflight.status_code == 200
    for response in (too_large, preflight):
        assert response.headers["x-content-type-options"] == "nosniff" and response.headers["x-frame-options"] == "DENY"
        assert "frame-ancestors 'none'" in response.headers["content-security-policy"]


def test_body_limit_counts_the_bytes_read_not_the_declared_length(client):
    client.cookies.clear()
    chunked = client.post("/api/auth/login", content=iter([b"x" * 600_000, b"x" * 600_000]), headers=WEB)
    assert "content-length" not in chunked.request.headers
    assert chunked.status_code == 413 and chunked.json() == {"detail": "Request body too large"}
    assert chunked.headers["x-content-type-options"] == "nosniff"
    small = client.post("/api/auth/login", content=iter([b'{"email": "nobody@example.org", ', b'"password": "wrong-password-1"}']),
                        headers={**WEB, "Content-Type": "application/json"})
    assert small.status_code == 401


def test_hsts_is_sent_for_https_deployments(client, monkeypatch):
    monkeypatch.setattr(settings, "hsts_max_age", 31536000)
    assert client.get("/api/v1/health").headers["strict-transport-security"] == "max-age=31536000"
    monkeypatch.setattr(settings, "hsts_include_subdomains", True)
    assert client.get("/api/v1/health").headers["strict-transport-security"] == "max-age=31536000; includeSubDomains"


def test_interactive_api_docs_keep_working_under_their_own_policy(client):
    docs = client.get("/api/docs")
    policy = docs.headers["content-security-policy"]
    assert docs.status_code == 200 and "swagger-ui" in docs.text
    assert "https://cdn.jsdelivr.net" in policy and "frame-ancestors 'none'" in policy and "object-src 'none'" in policy


# ---------- ASN privacy ----------
def test_asn_is_private_to_the_owner_and_never_published(client, db):
    sign_up(client)
    created = client.post("/api/v1/me/agents", json={"label": "asn", "country": "NL", "network_type": "residential", "asn": 64512},
                          headers=WEB).json()
    assert created["agent"]["asn"] == 64512
    assert submit(client, created["key"], [measurement()]).json()["accepted"] == 1
    evidence = client.get("/api/v1/services/wikipedia/measurements?country=NL").json()["items"]
    assert evidence and all("asn" not in item for item in evidence)
    public_paths = [
        "/api/v1/services/wikipedia/measurements?country=NL", "/api/v1/measurements/latest?limit=100", "/api/v1/coverage",
        "/api/v1/services/wikipedia", "/api/v1/countries/NL", "/api/v1/export?format=json&days=1&country=NL",
        "/api/v1/export?format=csv&days=1&country=NL", "/api/v1/export?format=json&days=1&granularity=hour",
        "/api/v1/countries", "/api/v1/stats", "/api/v1/map", "/api/v1/alerts", "/api/v1/history?service=wikipedia&country=NL",
    ]
    for path in public_paths:
        response = client.get(path)
        body = response.text
        assert response.status_code == 200, (path, body[:200])
        assert "asn" not in body.lower() and "64512" not in body, path
    stored = db.measurements.find_one({"agent_public_id": created["agent"]["public_id"]})
    assert stored is not None and "asn" not in stored
    assert client.get("/api/v1/me/agents").json()["items"][0]["asn"] == 64512
    client.post("/api/auth/logout", headers=WEB)


def test_asn_is_stripped_from_measurements_written_by_earlier_versions(client, db):
    assert db.migrations.find_one({"_id": "measurements-without-asn"}) is not None
    legacy = db.measurements.find_one({"service_slug": "wikipedia"}, {"_id": 0})
    assert legacy is not None
    legacy_id = f"legacy-{uuid.uuid4().hex[:8]}"
    db.measurements.insert_one({**legacy, "_id": legacy_id, "client_measurement_id": legacy_id, "asn": 64512})
    assert client.portal.call(database.strip_measurement_asn) == 1
    stored = db.measurements.find_one({"_id": legacy_id})
    assert "asn" not in stored and stored["service_slug"] == "wikipedia"
    assert db.measurements.count_documents({"asn": {"$exists": True}}) == 0


# ---------- RSS link origin ----------
def test_rss_links_use_the_configured_origin_not_request_headers(client, db):
    db.alert_events.insert_one({
        "_id": str(uuid.uuid4()), "event_id": f"evt_{uuid.uuid4().hex[:8]}", "service_slug": "github", "service_name": "GitHub",
        "country": "BR", "country_name": "Brazil", "vantage": "community", "from_status": "available", "to_status": "partial",
        "observed_at": utcnow(), "observation": "Observed.", "disclaimer": "Observation only.",
    })
    forged = {"Host": "evil.example", "X-Forwarded-Host": "evil.example", "X-Forwarded-Proto": "http",
              "Forwarded": "host=evil.example;proto=http"}
    rss = client.get("/api/v1/alerts/rss", headers=forged)
    assert rss.status_code == 200 and "evil.example" not in rss.text
    assert "<link>https://webborders.test/services/github</link>" in rss.text
    assert "<link>https://webborders.test/alerts</link>" in rss.text


def test_rss_is_disabled_without_a_configured_origin(client, monkeypatch):
    monkeypatch.setattr(settings, "public_base_url", "")
    response = client.get("/api/v1/alerts/rss", headers={"Host": "evil.example"})
    assert response.status_code == 503 and "evil.example" not in response.text


@pytest.mark.parametrize("raw, expected", [
    ("https://example.org", "https://example.org"), ("https://Example.org/", "https://example.org"),
    ("http://localhost:8080", "http://localhost:8080"), ("https://[2001:db8::1]:8443", "https://[2001:db8::1]:8443"), ("", ""),
])
def test_public_base_url_is_normalised_to_an_origin(raw, expected):
    assert parse_public_base_url(raw) == expected


@pytest.mark.parametrize("raw", [
    "example.org", "//example.org", "ftp://example.org", "javascript:alert(1)", "https://user:pw@example.org",
    "https://example.org/path", "https://example.org?x=1", "https://example.org#x", "https://exa mple.org",
    "https://example.org\r\nX-Injected: 1", "https://example.org:port", "https://<script>", "https://",
])
def test_invalid_public_base_url_is_rejected(raw):
    with pytest.raises(ValueError):
        parse_public_base_url(raw)
