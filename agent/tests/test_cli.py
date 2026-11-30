import pytest

from webborders_agent.cli import build_parser, main
from webborders_agent.client import ApiClient


def test_run_requires_key(capsys):
    assert main(["run", "--server", "https://example.org"]) == 2
    assert "agent key is required" in capsys.readouterr().err


def test_plain_http_server_is_refused_by_default():
    with pytest.raises(ValueError):
        ApiClient("http://example.org", key="x")
    assert ApiClient("http://localhost:8001", key="x", allow_insecure=True).base == "http://localhost:8001"


def test_parser_defaults():
    args = build_parser().parse_args(["check", "--server", "https://example.org", "--service", "github"])
    assert args.command == "check" and args.service == "github" and args.allow_insecure_server is False
