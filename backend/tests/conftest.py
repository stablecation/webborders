import os
import uuid
from unittest.mock import AsyncMock, patch
from urllib.parse import parse_qs, urlparse

os.environ["GITHUB_CLIENT_ID"] = "test-client"
os.environ["GITHUB_CLIENT_SECRET"] = "test-secret"

TEST_DB = f"webborders_pytest_{uuid.uuid4().hex[:8]}"
os.environ["DB_NAME"] = TEST_DB
os.environ.setdefault("MONGO_URL", "mongodb://localhost:27017")
os.environ["JWT_SECRET"] = "test-jwt-secret-" + uuid.uuid4().hex
os.environ["IP_HASH_SECRET"] = "test-ip-secret-" + uuid.uuid4().hex
os.environ["ADMIN_EMAIL"] = "admin@example.org"
os.environ["ADMIN_PASSWORD"] = "pytest-admin-password"
os.environ["REFERENCE_AGENT_ENABLED"] = "false"
os.environ["COOKIE_SECURE"] = "false"
os.environ["TRUSTED_PROXIES"] = ""
os.environ["TRUSTED_PROXY_HOPS"] = "1"
os.environ["PUBLIC_BASE_URL"] = "https://webborders.test"
os.environ["HSTS_MAX_AGE"] = "0"
os.environ["REGISTRATIONS_PER_IP_PER_HOUR"] = "1000"
os.environ["CORS_ORIGINS"] = "http://localhost:3000"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from pymongo import MongoClient  # noqa: E402

import server  # noqa: E402

WEB = {"X-WebBorders-Client": "web"}
PASSWORD = "correct-horse-battery"


def sign_up(client, email=None, password=PASSWORD) -> str:
    client.cookies.clear()
    email = email or f"pytest-{uuid.uuid4().hex[:8]}@example.org"
    github_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, email).int)
    if email == "admin@example.org":
        with MongoClient(os.environ["MONGO_URL"]) as mongo:
            mongo[TEST_DB].users.update_one({"email": email}, {"$set": {"github_id": github_id}})
    start = client.get("/api/auth/github", follow_redirects=False)
    state = parse_qs(urlparse(start.headers["location"]).query)["state"][0]
    with patch("webborders.github_login.identity", AsyncMock(return_value=(github_id, "test-user", email))):
        result = client.get("/api/auth/github/callback", params={"state": state, "code": "test"}, follow_redirects=False)
    assert result.headers["location"] == "/account"
    return email


@pytest.fixture(scope="session")
def client():
    with TestClient(server.app) as test_client:
        yield test_client
    MongoClient(os.environ["MONGO_URL"]).drop_database(TEST_DB)


@pytest.fixture
def user_client(client):
    """A fresh contributor session."""
    sign_up(client)
    return client


@pytest.fixture
def agent_key(user_client):
    response = user_client.post("/api/v1/me/agents", json={"label": "pytest", "country": "DE", "network_type": "residential"}, headers=WEB)
    assert response.status_code == 201, response.text
    return response.json()["key"]
