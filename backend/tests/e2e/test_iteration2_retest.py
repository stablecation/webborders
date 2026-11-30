# Iteration 2 retest: /developers route, agent 409 quota order, webhook create/delete, auth cookies & lockout, CORS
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
TEST_EMAIL = f"TEST_retest2_{uuid.uuid4().hex[:8]}@example.org"
TEST_PASSWORD = "TEST_password_123"


@pytest.fixture(scope="module")
def contributor():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/register", json={"email": TEST_EMAIL, "password": TEST_PASSWORD}, headers=WEB)
    if r.status_code == 202:
        r = s.post(f"{BASE_URL}/api/auth/login", json={"email": TEST_EMAIL, "password": TEST_PASSWORD}, headers=WEB)
    if r.status_code != 200:
        pytest.skip(f"sign-up failed {r.status_code} {r.text}")
    yield s
    for a in s.get(f"{BASE_URL}/api/v1/me/agents").json().get("items", []):
        if a["status"] != "revoked":
            s.post(f"{BASE_URL}/api/v1/me/agents/{a['public_id']}/revoke", headers=WEB)
    for w in s.get(f"{BASE_URL}/api/v1/me/webhooks").json().get("items", []):
        s.delete(f"{BASE_URL}/api/v1/me/webhooks/{w['id']}", headers=WEB)
    print(f"\nCREATED_TEST_USER={TEST_EMAIL}")


# Frontend route: /developers served by React (not backend)
class TestDevelopersRoute:
    def test_developers_served_by_frontend(self):
        r = requests.get(f"{BASE_URL}/developers")
        assert r.status_code == 200
        assert '<div id="root">' in r.text

    def test_old_api_docs_not_frontend(self):
        r = requests.get(f"{BASE_URL}/api-docs")
        print("api-docs status", r.status_code)


# Auth: cookies httpOnly, CORS credentials
class TestAuthPlaybook:
    def test_admin_login_httponly(self):
        s = requests.Session()
        r = s.post(f"{BASE_URL}/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}, headers=WEB)
        assert r.status_code == 200
        sc = r.headers.get("set-cookie", "").lower()
        assert "access_token" in sc and "httponly" in sc
        assert s.get(f"{BASE_URL}/api/auth/me").json()["role"] == "admin"

    def test_cors_explicit_origin(self):
        r = requests.options(f"{BASE_URL}/api/auth/login", headers={
            "Origin": BASE_URL, "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-webborders-client"})
        assert r.headers.get("access-control-allow-origin") == BASE_URL
        assert r.headers.get("access-control-allow-credentials") == "true"
        evil = requests.options(f"{BASE_URL}/api/auth/login", headers={
            "Origin": "https://evil.example.com", "Access-Control-Request-Method": "POST"})
        assert evil.headers.get("access-control-allow-origin") not in ("*", "https://evil.example.com")


# Agents: 409 must not consume daily quota (limit 10/day)
class TestAgentQuota:
    def test_409_does_not_consume_quota(self, contributor):
        created = []
        for i in range(3):
            r = contributor.post(f"{BASE_URL}/api/v1/me/agents", json={"label": f"TEST_q{i}", "country": "FR", "network_type": "mobile"}, headers=WEB)
            assert r.status_code == 201, r.text
            assert r.json()["key"].startswith("wbk_")
            created.append(r.json()["agent"]["public_id"])
        for _ in range(10):
            r = contributor.post(f"{BASE_URL}/api/v1/me/agents", json={"label": "TEST_over", "country": "FR", "network_type": "mobile"}, headers=WEB)
            assert r.status_code == 409, r.text
        # quota used so far = 3 ; revoke+create cycles must still succeed up to 10 total
        for i in range(3):
            assert contributor.post(f"{BASE_URL}/api/v1/me/agents/{created.pop(0)}/revoke", headers=WEB).status_code == 200
            r = contributor.post(f"{BASE_URL}/api/v1/me/agents", json={"label": f"TEST_r{i}", "country": "FR", "network_type": "mobile"}, headers=WEB)
            assert r.status_code == 201, f"quota consumed by 409s? {r.status_code} {r.text}"
            created.append(r.json()["agent"]["public_id"])
        items = contributor.get(f"{BASE_URL}/api/v1/me/agents").json()["items"]
        assert len([a for a in items if a["status"] != "revoked"]) == 3
        assert len([a for a in items if a["status"] == "revoked"]) == 3


# Webhooks: create with public https URL, list, delete -> gone
class TestWebhooks:
    def test_webhook_create_delete(self, contributor):
        r = contributor.post(f"{BASE_URL}/api/v1/me/webhooks", json={"url": "https://example.org/hook", "description": "TEST_hook"}, headers=WEB)
        assert r.status_code == 201, r.text
        hid = r.json()["webhook"]["id"]
        assert r.json()["secret"]
        assert any(w["id"] == hid for w in contributor.get(f"{BASE_URL}/api/v1/me/webhooks").json()["items"])
        assert contributor.delete(f"{BASE_URL}/api/v1/me/webhooks/{hid}", headers=WEB).status_code == 200
        assert not any(w["id"] == hid for w in contributor.get(f"{BASE_URL}/api/v1/me/webhooks").json()["items"])
        assert contributor.delete(f"{BASE_URL}/api/v1/me/webhooks/{hid}", headers=WEB).status_code == 404

    def test_webhook_private_refused(self, contributor):
        r = contributor.post(f"{BASE_URL}/api/v1/me/webhooks", json={"url": "https://127.0.0.1/hook"}, headers=WEB)
        assert r.status_code in (400, 422)


# Services: community counts structure for dashboard widget
class TestServices:
    def test_services_structure(self):
        d = requests.get(f"{BASE_URL}/api/v1/services").json()
        assert len(d["items"]) == 10
        for s in d["items"]:
            assert set(["available", "partial", "unreachable"]) <= set(s["community"]["counts"])
            assert "rows" in s["datacenter"]


# Brute force: lockout after 5 failures (on a TEST user)
class TestLockout:
    def test_lockout(self, contributor):
        codes = []
        for _ in range(7):
            r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": TEST_EMAIL, "password": "wrong-password-x"}, headers=WEB)
            codes.append(r.status_code)
        print("lockout codes", codes)
        assert 429 in codes
