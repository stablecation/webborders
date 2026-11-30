import uuid

from tests.conftest import WEB
from webborders.timeutil import utcnow


def measurement(service="wikipedia", target="portal", **overrides):
    data = {
        "client_measurement_id": str(uuid.uuid4()),
        "service_slug": service,
        "target_id": target,
        "started_at": utcnow().isoformat(),
        "dns": {"ok": True, "duration_ms": 10, "addresses": ["208.80.154.224"]},
        "tcp": {"ok": True, "duration_ms": 20, "address": "208.80.154.224", "port": 443},
        "tls": {"ok": True, "duration_ms": 30, "version": "TLSv1.3"},
        "http": {"ok": True, "duration_ms": 40, "status_code": 200, "marker_found": True},
        "total_ms": 110,
    }
    data.update(overrides)
    return data


def submit(client, key, items):
    return client.post("/api/v1/agent/measurements", json={"agent_version": "0.1.0", "measurements": items},
                       headers={"Authorization": f"Bearer {key}"})


def test_public_endpoints_report_insufficient_data_without_measurements(client):
    services = client.get("/api/v1/services").json()
    assert services["total"] >= 10
    assert client.get("/api/v1/stats").json()["demo_data"] is False
    country = client.get("/api/v1/countries/BR").json()
    assert all(s["status"] == "insufficient_data" for s in country["services"]["community"])
    assert client.get("/api/v1/map?service=github").json()["countries"] == []
    history = client.get("/api/v1/services/github/history?country=BR&days=2").json()
    assert history["bucket"] == "hour" and all(p["samples"] == 0 and p["ok_ratio"] is None for p in history["series"])
    assert client.get("/api/v1/services/nope").status_code == 404
    assert client.get("/api/v1/countries/ZZ").status_code == 400


def test_agent_submission_validation_and_duplicates(client, agent_key):
    tasks = client.get("/api/v1/agent/tasks", headers={"Authorization": f"Bearer {agent_key}"})
    assert tasks.status_code == 200 and len(tasks.json()["targets"]) >= 10
    first = measurement()
    implausible = measurement(service="github-api", target="api-root", total_ms=1,
                              http={"ok": True, "duration_ms": 400, "status_code": 200, "marker_found": True})
    batch = [first, measurement(service="github", target="homepage"), measurement(service="unknown-service"), implausible]
    response = submit(client, agent_key, batch)
    body = response.json()
    assert response.status_code == 200 and body["accepted"] == 2
    assert sorted(r["reason"] for r in body["rejected"]) == ["implausible_duration", "unknown_service"]
    again = submit(client, agent_key, [first, measurement()]).json()
    assert again["accepted"] == 0 and sorted(r["reason"] for r in again["rejected"]) == ["duplicate", "too_frequent"]
    evidence = client.get("/api/v1/services/wikipedia/measurements?country=DE").json()["items"]
    assert evidence and evidence[0]["outcome"] == "ok" and evidence[0]["vantage"] == "community"
    assert "owner_key" not in evidence[0] and "agent_id" not in evidence[0]


def test_single_agent_never_reaches_corroborated_status(client, agent_key):
    items = [measurement(service="duckduckgo", target="homepage", started_at=(utcnow().replace(microsecond=0)).isoformat())]
    assert submit(client, agent_key, items).json()["accepted"] == 1
    rows = client.get("/api/v1/services/duckduckgo").json()["status"]["community"]
    assert rows[0]["status"] == "insufficient_data" and rows[0]["confidence"] == "single_vantage"


def test_agent_auth_failures(client, user_client, agent_key):
    assert client.get("/api/v1/agent/tasks").status_code == 401
    assert client.get("/api/v1/agent/tasks", headers={"Authorization": "Bearer wbk_000000000000_" + "x" * 43}).status_code == 401
    public_id = client.get("/api/v1/me/agents").json()["items"][0]["public_id"]
    assert client.post(f"/api/v1/me/agents/{public_id}/revoke", headers=WEB).status_code == 200
    assert client.get("/api/v1/agent/tasks", headers={"Authorization": f"Bearer {agent_key}"}).status_code == 401


def test_schema_violation_is_rejected(client, agent_key):
    bad = measurement()
    bad["unexpected"] = True
    assert submit(client, agent_key, [bad]).status_code == 422
    assert submit(client, agent_key, [measurement() for _ in range(51)]).status_code == 422


def test_account_rules(client, user_client):
    assert client.post("/api/v1/me/agents", json={"label": "x", "country": "DE", "network_type": "residential"}).status_code == 403
    assert client.post("/api/v1/me/agents", json={"label": "x", "country": "QQ", "network_type": "residential"}, headers=WEB).status_code == 422
    rejected = client.post("/api/v1/me/webhooks", json={"url": "https://127.0.0.1/hook"}, headers=WEB)
    assert rejected.status_code == 400 and "rejected" in rejected.json()["detail"]
    assert client.post("/api/v1/me/webhooks", json={"url": "http://hooks.example.com/x"}, headers=WEB).status_code == 400
    assert client.get("/api/v1/admin/overview").status_code == 403


def test_admin_can_suspend_and_reinstate(client, agent_key):
    public_id = client.get("/api/v1/me/agents").json()["items"][0]["public_id"]
    client.post("/api/auth/logout", headers=WEB)
    login = client.post("/api/auth/login", json={"email": "admin@example.org", "password": "pytest-admin-password"}, headers=WEB)
    assert login.status_code == 200 and login.json()["role"] == "admin"
    assert client.post(f"/api/v1/admin/agents/{public_id}/suspend", json={"reason": "test"}, headers=WEB).status_code == 200
    assert client.get("/api/v1/agent/tasks", headers={"Authorization": f"Bearer {agent_key}"}).status_code == 403
    assert client.post(f"/api/v1/admin/agents/{public_id}/reinstate", headers=WEB).status_code == 200
    assert client.get("/api/v1/agent/tasks", headers={"Authorization": f"Bearer {agent_key}"}).status_code == 200
    client.post("/api/auth/logout", headers=WEB)


def test_login_lockout_and_errors(client):
    payload = {"email": "nobody@example.org", "password": "wrong"}
    codes = [client.post("/api/auth/login", json=payload, headers=WEB).status_code for _ in range(6)]
    assert codes[:5] == [401] * 5 and codes[5] == 429


def test_exports_and_feeds(client):
    csv_response = client.get("/api/v1/export?format=csv&days=7")
    assert csv_response.status_code == 200 and csv_response.text.startswith("period_start")
    json_response = client.get("/api/v1/export?format=json&days=7").json()
    assert json_response["meta"]["demo_data"] is False and "rows" in json_response
    assert client.get("/api/v1/export?format=xml").status_code == 400
    rss = client.get("/api/v1/alerts/rss")
    assert rss.status_code == 200 and rss.text.startswith("<?xml")
    coverage = client.get("/api/v1/coverage").json()
    assert all("label" not in a and "owner_id" not in a for a in coverage["agents"])
    assert client.get("/api/v1/methodology").json()["min_samples"] >= 1
    assert client.get("/api/v1/contributor-tasks").status_code == 200
    assert client.get("/api/v1/docs/contributing").status_code == 200
    assert client.get("/api/v1/docs/../../etc/passwd").status_code == 404
