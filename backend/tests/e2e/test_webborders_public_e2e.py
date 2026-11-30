# End-to-end regression tests against the PUBLIC preview URL (public API, auth, account, agent API, webhooks, admin)
import io
import os
import uuid
import zipfile
from datetime import datetime, timezone

import pytest
import requests

# Opt-in: runs only when a deployed instance and its owner credentials are provided via the environment.
BASE_URL = (os.environ.get("E2E_BASE_URL") or "").rstrip("/")
ADMIN_EMAIL = os.environ.get("E2E_ADMIN_EMAIL", "")
ADMIN_PASSWORD = os.environ.get("E2E_ADMIN_PASSWORD", "")
pytestmark = pytest.mark.skipif(not (BASE_URL and ADMIN_EMAIL and ADMIN_PASSWORD),
                                reason="set E2E_BASE_URL, E2E_ADMIN_EMAIL and E2E_ADMIN_PASSWORD to run end-to-end tests")
WEB = {"X-WebBorders-Client": "web"}
TEST_EMAIL = f"TEST_qa_{uuid.uuid4().hex[:8]}@example.org"
TEST_PASSWORD = "TEST_password_123"


def _login(email, password):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": password}, headers=WEB)
    return s, r


@pytest.fixture(scope="module")
def contributor():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/register", json={"email": TEST_EMAIL, "password": TEST_PASSWORD}, headers=WEB)
    if r.status_code == 202:
        s, r = _login(TEST_EMAIL, TEST_PASSWORD)
    if r.status_code != 200:
        pytest.skip(f"contributor auth failed {r.status_code} {r.text}")
    yield s
    # soft cleanup: revoke agents, delete webhooks
    for a in s.get(f"{BASE_URL}/api/v1/me/agents").json().get("items", []):
        if a["status"] != "revoked":
            s.post(f"{BASE_URL}/api/v1/me/agents/{a['public_id']}/revoke", headers=WEB)
    for w in s.get(f"{BASE_URL}/api/v1/me/webhooks").json().get("items", []):
        s.delete(f"{BASE_URL}/api/v1/me/webhooks/{w['id']}", headers=WEB)


# ---------- Public API ----------
class TestPublicAPI:
    def test_health(self):
        d = requests.get(f"{BASE_URL}/api/v1/health").json()
        assert d["status"] == "ok"

    def test_stats_honest(self):
        d = requests.get(f"{BASE_URL}/api/v1/stats").json()
        assert d["demo_data"] is False
        assert d["services_monitored"] == 10
        assert d["agents_online"]["datacenter"] >= 1

    @pytest.mark.parametrize("path", [
        "/services", "/services/wikipedia", "/services/wikipedia/history", "/services/wikipedia/measurements",
        "/measurements/latest", "/history", "/map?vantage=community", "/map?vantage=datacenter",
        "/compare?services=wikipedia,github&countries=US", "/countries", "/countries/US", "/coverage", "/alerts",
        "/methodology", "/data-quality", "/export/formats", "/docs", "/contributor-tasks", "/targets",
    ])
    def test_public_json_endpoints(self, path):
        r = requests.get(f"{BASE_URL}/api/v1{path}")
        assert r.status_code == 200, r.text
        assert isinstance(r.json(), (dict, list))
        assert "\"_id\"" not in r.text

    def test_unknown_service_404(self):
        assert requests.get(f"{BASE_URL}/api/v1/services/nope-not-real").status_code == 404

    def test_contributor_tasks_30(self):
        d = requests.get(f"{BASE_URL}/api/v1/contributor-tasks").json()
        items = d["tasks"]
        assert len(items) == 30

    def test_rss(self):
        r = requests.get(f"{BASE_URL}/api/v1/alerts/rss")
        assert r.status_code == 200 and "<rss" in r.text

    def test_export_csv_json(self):
        r = requests.get(f"{BASE_URL}/api/v1/export?format=csv")
        assert r.status_code == 200 and "csv" in r.headers.get("content-type", "")
        r = requests.get(f"{BASE_URL}/api/v1/export?format=json")
        assert r.status_code == 200

    def test_docs_detail(self):
        d = requests.get(f"{BASE_URL}/api/v1/docs").json()
        items = d["items"] if isinstance(d, dict) else d
        name = items[0]["name"] if isinstance(items[0], dict) else items[0]
        r = requests.get(f"{BASE_URL}/api/v1/docs/{name}")
        assert r.status_code == 200
        assert requests.get(f"{BASE_URL}/api/v1/docs/..%2Fetc").status_code in (400, 404)

    def test_agent_zip(self):
        r = requests.get(f"{BASE_URL}/api/v1/downloads/agent.zip")
        assert r.status_code == 200
        z = zipfile.ZipFile(io.BytesIO(r.content))
        assert any("webborders_agent" in n for n in z.namelist())

    def test_community_map_empty(self):
        d = requests.get(f"{BASE_URL}/api/v1/map?vantage=community").json()
        assert d["countries"] == [] or all(c["status"] == "insufficient_data" for c in d["countries"])

    def test_no_censorship_wording(self):
        for p in ["/methodology", "/services/wikipedia", "/countries/US"]:
            assert "censor" not in requests.get(f"{BASE_URL}/api/v1{p}").text.lower()


# ---------- Auth ----------
class TestAuth:
    def test_login_requires_client_header(self):
        r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
        assert r.status_code == 403

    def test_admin_login_cookies(self):
        s, r = _login(ADMIN_EMAIL, ADMIN_PASSWORD)
        assert r.status_code == 200 and r.json()["role"] == "admin"
        sc = r.headers.get("set-cookie", "").lower()
        assert "httponly" in sc and "access_token" in sc
        assert s.get(f"{BASE_URL}/api/auth/me").json()["email"] == ADMIN_EMAIL

    def test_wrong_password(self):
        _, r = _login(ADMIN_EMAIL, "definitely-wrong-pw")
        assert r.status_code == 401

    def test_short_password_register(self):
        r = requests.post(f"{BASE_URL}/api/auth/register", json={"email": "TEST_short@example.org", "password": "short"}, headers=WEB)
        assert r.status_code == 422

    def test_me_and_logout(self, contributor):
        me = contributor.get(f"{BASE_URL}/api/auth/me").json()
        assert me["email"] == TEST_EMAIL.lower() and me["role"] == "contributor"
        s, _ = _login(TEST_EMAIL, TEST_PASSWORD)
        assert s.post(f"{BASE_URL}/api/auth/logout", headers=WEB).status_code == 200
        assert s.get(f"{BASE_URL}/api/auth/me").status_code == 401

    def test_contributor_denied_admin(self, contributor):
        assert contributor.get(f"{BASE_URL}/api/v1/admin/overview").status_code == 403


# ---------- Agents + agent API ----------
def _measurement(slug, target_id, offset_s=0):
    now = datetime.now(timezone.utc).isoformat()
    return {
        "client_measurement_id": str(uuid.uuid4()), "service_slug": slug, "target_id": target_id, "started_at": now,
        "dns": {"ok": True, "duration_ms": 10, "addresses": ["93.184.216.34"]},
        "tcp": {"ok": True, "duration_ms": 20, "address": "93.184.216.34", "port": 443},
        "tls": {"ok": True, "duration_ms": 30, "version": "TLSv1.3"},
        "http": {"ok": True, "duration_ms": 40, "status_code": 200, "body_bytes": 100, "marker_found": True},
        "total_ms": 100,
    }


class TestAgents:
    def test_agent_lifecycle(self, contributor):
        r = contributor.post(f"{BASE_URL}/api/v1/me/agents", json={"label": "TEST_agent", "country": "DE", "network_type": "residential"}, headers=WEB)
        assert r.status_code == 201, r.text
        key, pid = r.json()["key"], r.json()["agent"]["public_id"]
        assert key.startswith("wbk_")
        listed = contributor.get(f"{BASE_URL}/api/v1/me/agents").json()["items"]
        assert any(a["public_id"] == pid for a in listed)
        auth = {"Authorization": f"Bearer {key}"}
        tasks = requests.get(f"{BASE_URL}/api/v1/agent/tasks", headers=auth).json()
        assert tasks["agent"]["vantage"] == "community" and len(tasks["targets"]) >= 1
        t = tasks["targets"][0]
        m = _measurement(t["service_slug"], t["target_id"])
        bad_svc = _measurement("not-a-service", "homepage")
        bad_dur = _measurement(tasks["targets"][1]["service_slug"], tasks["targets"][1]["target_id"])
        bad_dur["dns"]["duration_ms"] = 100000
        bad_dur["total_ms"] = 100000
        r = requests.post(f"{BASE_URL}/api/v1/agent/measurements", headers=auth, json={"agent_version": "0.1.0", "measurements": [m, bad_svc, bad_dur]})
        assert r.status_code == 200, r.text
        res = r.json()
        reasons = {x["reason"] for x in res["rejected"]}
        assert res["accepted"] == 1, res
        assert "unknown_service" in reasons and "implausible_duration" in reasons
        r = requests.post(f"{BASE_URL}/api/v1/agent/measurements", headers=auth, json={"agent_version": "0.1.0", "measurements": [m]})
        assert r.json()["accepted"] == 0 and r.json()["rejected"][0]["reason"] == "duplicate"
        assert contributor.post(f"{BASE_URL}/api/v1/me/agents/{pid}/revoke", headers=WEB).status_code == 200
        assert requests.get(f"{BASE_URL}/api/v1/agent/tasks", headers=auth).status_code in (401, 403)

    def test_max_three_active(self, contributor):
        created = []
        try:
            for i in range(4):
                r = contributor.post(f"{BASE_URL}/api/v1/me/agents", json={"label": f"TEST_cap{i}", "country": "FR", "network_type": "mobile"}, headers=WEB)
                if r.status_code == 201:
                    created.append(r.json()["agent"]["public_id"])
                else:
                    assert r.status_code == 409, r.text
                    break
            active = [a for a in contributor.get(f"{BASE_URL}/api/v1/me/agents").json()["items"] if a["status"] != "revoked"]
            assert len(active) <= 3
            assert r.status_code == 409
        finally:
            for pid in created:
                contributor.post(f"{BASE_URL}/api/v1/me/agents/{pid}/revoke", headers=WEB)

    def test_bad_key(self):
        assert requests.get(f"{BASE_URL}/api/v1/agent/tasks", headers={"Authorization": "Bearer junk"}).status_code == 401


# ---------- Webhooks ----------
class TestWebhooks:
    @pytest.mark.parametrize("url", ["https://127.0.0.1/x", "https://localhost/x", "http://example.org/x",
                                     "https://metadata.google.internal/x", "https://10.0.0.1/x"])
    def test_ssrf_refused(self, contributor, url):
        r = contributor.post(f"{BASE_URL}/api/v1/me/webhooks", json={"url": url}, headers=WEB)
        assert r.status_code == 400, r.text

    def test_public_webhook_flow(self, contributor):
        r = contributor.post(f"{BASE_URL}/api/v1/me/webhooks", json={"url": "https://example.org/hook", "description": "TEST_hook"}, headers=WEB)
        assert r.status_code == 201, r.text
        wid = r.json()["webhook"]["id"]
        assert r.json()["secret"].startswith("whsec_")
        t = contributor.post(f"{BASE_URL}/api/v1/me/webhooks/{wid}/test", headers=WEB)
        assert t.status_code == 200 and "ok" in t.json()
        d = contributor.get(f"{BASE_URL}/api/v1/me/webhooks/{wid}/deliveries").json()["items"]
        assert len(d) >= 1
        assert contributor.delete(f"{BASE_URL}/api/v1/me/webhooks/{wid}", headers=WEB).status_code == 200
        assert contributor.get(f"{BASE_URL}/api/v1/me/webhooks/{wid}/deliveries").status_code == 404


# ---------- Admin ----------
class TestAdmin:
    def test_admin_flow(self, contributor):
        admin, r = _login(ADMIN_EMAIL, ADMIN_PASSWORD)
        assert r.status_code == 200
        ov = admin.get(f"{BASE_URL}/api/v1/admin/overview").json()
        assert "users" in ov and "measurements" in ov
        a = contributor.post(f"{BASE_URL}/api/v1/me/agents", json={"label": "TEST_susp", "country": "DE", "network_type": "other"}, headers=WEB)
        assert a.status_code == 201, a.text
        pid, key = a.json()["agent"]["public_id"], a.json()["key"]
        s = admin.post(f"{BASE_URL}/api/v1/admin/agents/{pid}/suspend", json={"reason": "TEST"}, headers=WEB)
        assert s.status_code == 200
        assert requests.get(f"{BASE_URL}/api/v1/agent/tasks", headers={"Authorization": f"Bearer {key}"}).status_code == 403
        assert admin.post(f"{BASE_URL}/api/v1/admin/agents/{pid}/reinstate", headers=WEB).status_code == 200
        contributor.post(f"{BASE_URL}/api/v1/me/agents/{pid}/revoke", headers=WEB)
        # pause + re-enable
        try:
            p = admin.post(f"{BASE_URL}/api/v1/admin/services/duckduckgo/active", json={"active": False}, headers=WEB)
            assert p.status_code == 200 and p.json()["active"] is False
            slugs = [t["service_slug"] for t in requests.get(f"{BASE_URL}/api/v1/targets").json()["targets"]]
            assert "duckduckgo" not in slugs
        finally:
            admin.post(f"{BASE_URL}/api/v1/admin/services/duckduckgo/active", json={"active": True}, headers=WEB)
        slugs = [t["service_slug"] for t in requests.get(f"{BASE_URL}/api/v1/targets").json()["targets"]]
        assert "duckduckgo" in slugs
