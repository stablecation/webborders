# Security regression tests against a running deployment (opt-in, same environment variables as the other e2e suites).
# They verify the fixes in the real proxy topology: session revocation, enumeration, headers, ASN privacy, RSS and proxy trust.
import os
import uuid

import pytest
import requests

BASE_URL = (os.environ.get("E2E_BASE_URL") or "").rstrip("/")
ADMIN_EMAIL = os.environ.get("E2E_ADMIN_EMAIL", "")
ADMIN_PASSWORD = os.environ.get("E2E_ADMIN_PASSWORD", "")
pytestmark = pytest.mark.skipif(not (BASE_URL and ADMIN_EMAIL and ADMIN_PASSWORD),
                                reason="set E2E_BASE_URL, E2E_ADMIN_EMAIL and E2E_ADMIN_PASSWORD")
WEB = {"X-WebBorders-Client": "web"}
FORGED = "203.0.113.250"


def _login(email, password):
    session = requests.Session()
    return session, session.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": password}, headers=WEB)


@pytest.fixture(scope="module")
def admin():
    session, response = _login(ADMIN_EMAIL, ADMIN_PASSWORD)
    assert response.status_code == 200, response.text
    yield session
    session.post(f"{BASE_URL}/api/auth/logout", headers=WEB)


class TestSessionRevocation:
    def test_logout_invalidates_tokens_on_the_server(self):
        session, response = _login(ADMIN_EMAIL, ADMIN_PASSWORD)
        assert response.status_code == 200
        access, refresh = session.cookies.get("access_token"), session.cookies.get("refresh_token")
        bearer = {"Authorization": f"Bearer {access}"}
        assert requests.get(f"{BASE_URL}/api/auth/me", headers=bearer).status_code == 200
        assert session.post(f"{BASE_URL}/api/auth/logout").status_code == 403
        assert requests.get(f"{BASE_URL}/api/auth/me", headers=bearer).status_code == 200
        assert session.post(f"{BASE_URL}/api/auth/logout", headers=WEB).status_code == 200
        assert requests.get(f"{BASE_URL}/api/auth/me", headers=bearer).status_code == 401
        assert requests.get(f"{BASE_URL}/api/v1/admin/overview", headers=bearer).status_code == 401
        refresh_headers = {**WEB, "Cookie": f"refresh_token={refresh}"}
        assert requests.post(f"{BASE_URL}/api/auth/refresh", headers=refresh_headers).status_code == 401

    def test_other_sessions_survive(self, admin):
        other, response = _login(ADMIN_EMAIL, ADMIN_PASSWORD)
        assert response.status_code == 200
        other.post(f"{BASE_URL}/api/auth/logout", headers=WEB)
        assert admin.get(f"{BASE_URL}/api/auth/me").status_code == 200


class TestEnumeration:
    def test_registration_answers_identically_for_new_and_existing_accounts(self):
        fresh = f"TEST_sec_{uuid.uuid4().hex[:8]}@example.org"
        new = requests.post(f"{BASE_URL}/api/auth/register", json={"email": fresh, "password": "TEST_password_123"}, headers=WEB)
        existing = requests.post(f"{BASE_URL}/api/auth/register", json={"email": ADMIN_EMAIL, "password": "TEST_attacker_123"}, headers=WEB)
        assert new.status_code == existing.status_code == 202, (new.text, existing.text)
        assert new.json() == existing.json()
        for response in (new, existing):
            assert "access_token" not in response.headers.get("set-cookie", "")
        assert _login(ADMIN_EMAIL, ADMIN_PASSWORD)[1].status_code == 200
        print(f"\nCREATED_TEST_USER={fresh}")

    def test_login_failures_are_identical(self):
        unknown = _login(f"TEST_nobody_{uuid.uuid4().hex[:8]}@example.org", "TEST_wrong_123")[1]
        existing = _login(ADMIN_EMAIL, "TEST_wrong_123")[1]
        assert unknown.status_code == existing.status_code == 401
        assert unknown.json() == existing.json()
        assert _login(ADMIN_EMAIL, ADMIN_PASSWORD)[1].status_code == 200


class TestSecurityHeaders:
    @pytest.mark.parametrize("path, status", [("/api/v1/health", 200), ("/api/v1/services/nope-not-real", 404), ("/api/auth/me", 401)])
    def test_api_responses(self, path, status):
        response = requests.get(f"{BASE_URL}{path}")
        assert response.status_code == status
        headers = response.headers
        assert "default-src 'none'" in headers["content-security-policy"] and "frame-ancestors 'none'" in headers["content-security-policy"]
        assert headers["x-content-type-options"] == "nosniff" and headers["x-frame-options"] == "DENY"
        assert headers["referrer-policy"] == "no-referrer"
        if BASE_URL.startswith("https://"):
            assert headers["strict-transport-security"].startswith("max-age=")

    def test_interactive_docs_still_render(self):
        response = requests.get(f"{BASE_URL}/api/docs")
        assert response.status_code == 200 and "swagger-ui" in response.text
        assert "frame-ancestors 'none'" in response.headers["content-security-policy"]


class TestPrivacyAndFeeds:
    def test_public_measurements_and_exports_have_no_asn(self):
        for path in ("/measurements/latest?limit=100", "/services/wikipedia/measurements?limit=100", "/coverage",
                     "/export?format=json&days=7", "/export?format=csv&days=7"):
            response = requests.get(f"{BASE_URL}/api/v1{path}")
            assert response.status_code == 200 and "asn" not in response.text.lower(), path

    def test_rss_links_ignore_forged_host_headers(self, admin):
        configured = admin.get(f"{BASE_URL}/api/v1/admin/deployment-check").json()["config"]["public_base_url"]
        forged_headers = {"X-Forwarded-Host": "evil.example", "X-Forwarded-Proto": "http", "Forwarded": "host=evil.example;proto=http"}
        response = requests.get(f"{BASE_URL}/api/v1/alerts/rss", headers=forged_headers)
        assert response.status_code == 200 and "evil.example" not in response.text
        assert f"<link>{configured}/alerts</link>" in response.text


class TestProxyTopology:
    def test_forged_forwarded_for_is_not_believed(self, admin):
        honest = admin.get(f"{BASE_URL}/api/v1/admin/deployment-check").json()["client"]
        forged = admin.get(f"{BASE_URL}/api/v1/admin/deployment-check", headers={"X-Forwarded-For": FORGED, "X-Real-IP": FORGED}).json()["client"]
        assert forged["spoofable"] is False and forged["resolved"] != FORGED
        assert forged["resolved"] == honest["resolved"]
        print(f"\nCLIENT_SOURCE={honest['source']} REASON={honest['reason']}")
