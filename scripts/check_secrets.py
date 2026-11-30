#!/usr/bin/env python3
"""Fails when files that would be published contain credentials or private environment files.

Usage: python scripts/check_secrets.py [repository root]
"""
import re
import subprocess
import sys
from pathlib import Path

PRIVATE_NAME = re.compile(r"(^|/)(\.env(\.(?!example$)[^/]+)?|[^/]+\.(pem|p12|pfx|key)|id_(rsa|ed25519)|test_credentials\.md)$")
SKIP_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".webp", ".woff", ".woff2", ".zip", ".geojson", ".lock", ".pyc"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", "build", "dist", ".venv", "venv", ".pytest_cache", ".ruff_cache"}
CODE_SUFFIXES = {".py", ".js", ".jsx", ".ts", ".tsx"}
SECRET_NAMES = r"JWT_SECRET|IP_HASH_SECRET|ADMIN_PASSWORD|WEBBORDERS_AGENT_KEY|[A-Z0-9_]*(?:API_KEY|SECRET_KEY|ACCESS_TOKEN|PRIVATE_KEY)"
CONTENT_RULES = {
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "WebBorders agent key": re.compile(r"wbk_[0-9a-f]{12}_[A-Za-z0-9_\-]{40,}"),
    "webhook signing secret": re.compile(r"whsec_[A-Za-z0-9_\-]{32,}"),
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"),
    "provider secret key": re.compile(r"\bsk[-_](?:live|proj|ant)?[-_]?[A-Za-z0-9]{24,}\b"),
    "JSON Web Token": re.compile(r"\beyJ[A-Za-z0-9_\-]{8,}\.eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}"),
}
# KEY=value or KEY: value with a literal value (not empty, a ${VAR} reference or a <placeholder>), in config and docs files.
ASSIGNED_SECRET = re.compile(rf"^[ \t]*(?:export[ \t]+)?(?:{SECRET_NAMES})[ \t]*[=:][ \t]*[\"']?(?![\"']?[ \t]*(?:$|#|\$|<|\.\.\.|…))\S", re.M)


def published_files(root: Path) -> tuple[list[str], set[str]]:
    """(files to scan, files tracked by git). Without git every file below the root counts as tracked."""
    def git(*args):
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=True).stdout.split("\0")

    try:
        tracked = {name for name in git("ls-files", "-z") if name}
        candidates = tracked | {name for name in git("ls-files", "-z", "--others", "--exclude-standard") if name}
    except (OSError, subprocess.CalledProcessError):
        candidates = {str(p.relative_to(root)) for p in root.rglob("*") if p.is_file() and not SKIP_DIRS & set(p.relative_to(root).parts)}
        tracked = candidates
    return sorted(candidates), tracked


def scan(root: Path) -> list[str]:
    findings = []
    files, tracked = published_files(root)
    for name in files:
        path = root / name
        if PRIVATE_NAME.search(name):
            if name in tracked:
                findings.append(f"{name}: private file is part of the repository")
            continue
        if path.suffix.lower() in SKIP_SUFFIXES or not path.is_file() or path.stat().st_size > 1_000_000:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        rules = dict(CONTENT_RULES)
        if path.suffix.lower() not in CODE_SUFFIXES:
            rules["secret with a literal value"] = ASSIGNED_SECRET
        for label, pattern in rules.items():
            match = pattern.search(text)
            if match:
                findings.append(f"{name}:{text.count(chr(10), 0, match.start()) + 1}: {label}")
    return findings


if __name__ == "__main__":
    problems = scan(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1])
    for problem in problems:
        print(problem)
    print(f"check_secrets: {len(problems)} finding(s)")
    sys.exit(1 if problems else 0)
