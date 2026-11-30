"""Tests for the optional one-service deployment, without a live database."""
import re
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from webborders.config import Settings
from webborders.frontend import PAGE_CSP, mount_frontend
from webborders.http_security import API_CSP, SecurityHeadersMiddleware


class TestSingleServiceFrontend(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "build"
        self.root.mkdir()
        (self.root / "index.html").write_text('<html><div id="root"></div></html>')
        (self.root / "static").mkdir()
        (self.root / "static" / "main.js").write_text("console.log('loaded')")
        (self.root / "geo").mkdir()
        (self.root / "geo" / "map.geojson").write_text('{"type":"FeatureCollection","features":[]}')
        (Path(temp.name) / "private.txt").write_text("not public")
        (self.root / "escape").symlink_to(Path(temp.name) / "private.txt")
        (self.root / ".hidden").write_text("not public")
        self.app = FastAPI(openapi_url="/api/openapi.json")

        @self.app.get("/api/v1/health")
        async def health():
            return {"status": "ok"}

        self.app.add_middleware(SecurityHeadersMiddleware)
        mount_frontend(self.app, self.root)
        self.client = TestClient(self.app)
        self.addCleanup(self.client.close)

    def test_index_and_head(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn('<div id="root">', response.text)
        self.assertEqual(response.headers["content-security-policy"], PAGE_CSP)
        self.assertEqual(response.headers["x-frame-options"], "DENY")
        self.assertEqual(response.headers["x-content-type-options"], "nosniff")
        self.assertEqual(response.headers["cache-control"], "no-cache")
        head = self.client.head("/")
        self.assertEqual(head.status_code, 200)
        self.assertEqual(head.content, b"")

    def test_deep_link(self):
        response = self.client.get("/services/wikipedia", headers={"Accept": "text/html"})
        self.assertEqual(response.status_code, 200)
        self.assertIn('<div id="root">', response.text)
        self.assertEqual(response.headers["cache-control"], "no-cache")

    def test_static_and_map_assets(self):
        js = self.client.get("/static/main.js")
        self.assertEqual(js.status_code, 200)
        self.assertIn("javascript", js.headers["content-type"])
        self.assertIn("immutable", js.headers["cache-control"])
        self.assertEqual(self.client.get("/geo/map.geojson").status_code, 200)

    def test_missing_assets_and_private_files(self):
        for path in ("/static/missing.js", "/geo/missing", "/.hidden", "/%2e%2e/private.txt", "/escape"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path, headers={"Accept": "text/html"}).status_code, 404)

    def test_api_routes_and_unknown_api(self):
        health = self.client.get("/api/v1/health")
        self.assertEqual(health.json(), {"status": "ok"})
        self.assertEqual(health.headers["content-security-policy"], API_CSP)
        self.assertEqual(self.client.get("/api/openapi.json").status_code, 200)
        missing = self.client.get("/api/v1/missing", headers={"Accept": "text/html"})
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(missing.json(), {"detail": "Not Found"})

    def test_build_must_exist(self):
        with self.assertRaises(RuntimeError):
            mount_frontend(FastAPI(), self.root / "missing")

    def test_policy_matches_nginx(self):
        nginx = Path(__file__).resolve().parents[2] / "frontend/nginx-security-headers.conf"
        policy = re.search(r'add_header Content-Security-Policy "([^"]+)"', nginx.read_text()).group(1)
        self.assertEqual(PAGE_CSP, policy)

    def test_render_origin_fallback_and_override(self):
        with patch.dict("os.environ", {"PUBLIC_BASE_URL": "", "RENDER_EXTERNAL_URL": "https://webborders.onrender.com"}):
            self.assertEqual(Settings().public_base_url, "https://webborders.onrender.com")
        with patch.dict("os.environ", {"PUBLIC_BASE_URL": "https://example.org", "RENDER_EXTERNAL_URL": "https://webborders.onrender.com"}):
            self.assertEqual(Settings().public_base_url, "https://example.org")
