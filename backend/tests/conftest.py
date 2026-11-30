import os
import uuid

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
    """Registration never signs in, so a new account logs in explicitly. Cookies live on the shared client."""
    email = email or f"pytest-{uuid.uuid4().hex[:8]}@example.org"
    response = client.post("/api/auth/register", json={"email": email, "password": password}, headers=WEB)
    assert response.status_code == 202, response.text
    response = client.post("/api/auth/login", json={"email": email, "password": password}, headers=WEB)
    assert response.status_code == 200, response.text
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
