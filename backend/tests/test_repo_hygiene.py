"""The public repository must never contain credentials or private environment files."""
import importlib.util
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "check_secrets.py"
pytestmark = pytest.mark.skipif(not SCRIPT.is_file(), reason="scripts/check_secrets.py is not part of this checkout")


@pytest.fixture(scope="module")
def checker():
    spec = importlib.util.spec_from_file_location("check_secrets", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_repository_contains_no_secrets_or_private_env_files(checker):
    assert checker.scan(SCRIPT.parents[1]) == []


def test_scanner_detects_leaked_secrets(checker, tmp_path):
    agent_key = "wbk_" + "0" * 12 + "_" + "a" * 43
    token = ".".join(["eyJ" + "a" * 20, "eyJ" + "b" * 20, "c" * 20])
    (tmp_path / "notes.md").write_text(f"key: {agent_key}\n")
    (tmp_path / "session.txt").write_text(token)
    (tmp_path / "deploy.yml").write_text("env:\n  JWT_SECRET: " + "f" * 32 + "\n  ADMIN_PASSWORD: ${ADMIN_PASSWORD}\n")
    (tmp_path / ".env").write_text("JWT_SECRET=" + "f" * 32 + "\n")
    (tmp_path / ".env.example").write_text("JWT_SECRET=\nADMIN_PASSWORD=\n")
    (tmp_path / "id.pem").write_text("-----BEGIN " + "PRIVATE KEY-----\n")
    findings = "\n".join(checker.scan(tmp_path))
    for expected in ("notes.md:1: WebBorders agent key", "session.txt:1: JSON Web Token", "deploy.yml:2: secret with a literal value",
                     ".env: private file", "id.pem: private file"):
        assert expected in findings
    assert ".env.example" not in findings and "deploy.yml:3" not in findings


def test_untracked_private_env_files_are_not_published_but_tracked_ones_fail(checker, tmp_path):
    def git(*args):
        subprocess.run(["git", "-C", str(tmp_path), *args], check=True, capture_output=True)

    try:
        git("init", "-q")
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("git is not available")
    (tmp_path / ".env").write_text("JWT_SECRET=" + "f" * 32 + "\n")
    (tmp_path / "README.md").write_text("hello\n")
    assert checker.scan(tmp_path) == []
    git("add", "-f", ".env")
    assert checker.scan(tmp_path) == [".env: private file is part of the repository"]
