import socket
import threading

from webborders_agent.checks.base import ProbeContext
from webborders_agent.checks.http_check import HTTPCheck, build_request


def _serve(sock, payload: bytes):
    sock.recv(4096)
    sock.sendall(payload)
    sock.close()


def _ctx(marker=None, max_body=1024, method="GET"):
    return ProbeContext("example.org", 443, "/", method, 5.0, max_body, marker)


def _run(payload: bytes, ctx):
    client, server = socket.socketpair()
    thread = threading.Thread(target=_serve, args=(server, payload))
    thread.start()
    ctx.sock = client
    try:
        return HTTPCheck().run(ctx)
    finally:
        thread.join()
        client.close()


def test_request_is_minimal_and_identifies_agent():
    raw = build_request("GET", "example.org", "/robots.txt").decode()
    assert raw.startswith("GET /robots.txt HTTP/1.1\r\nHost: example.org\r\n")
    assert "WebBordersAgent/" in raw and "Cookie" not in raw


def test_successful_response_with_marker():
    body = b"<title>Wikipedia</title>"
    payload = b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\n\r\n%s" % (len(body), body)
    result = _run(payload, _ctx(marker="Wikipedia"))
    assert result["ok"] and result["status_code"] == 200
    assert result["marker_found"] is True and result["body_bytes"] == len(body)
    assert len(result["body_sha256"]) == 64 and result["body_truncated"] is False


def test_missing_marker_and_truncation():
    body = b"x" * 50
    payload = b"HTTP/1.1 200 OK\r\nContent-Length: 50\r\n\r\n" + body
    result = _run(payload, _ctx(marker="Wikipedia", max_body=10))
    assert result["ok"] and result["marker_found"] is False and result["body_truncated"] is True


def test_redirect_is_recorded_not_followed():
    payload = b"HTTP/1.1 301 Moved\r\nLocation: https://evil.example.net/x\r\nContent-Length: 0\r\n\r\n"
    ctx = _ctx()
    result = _run(payload, ctx)
    assert result["status_code"] == 301 and result["redirect_host"] == "evil.example.net"
    assert ctx.redirect_url == "https://evil.example.net/x"


def test_garbage_response_is_protocol_error():
    result = _run(b"NOT HTTP AT ALL\r\n\r\n", _ctx())
    assert result["ok"] is False and result["error"] == "protocol_error"
