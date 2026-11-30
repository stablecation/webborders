from __future__ import annotations

import time
from typing import Optional


def elapsed_ms(start: float) -> float:
    return round((time.perf_counter() - start) * 1000, 2)


class ProbeContext:
    """State shared by the checks of a single measurement chain."""

    def __init__(self, host: str, port: int, path: str, method: str, timeout: float,
                 max_body_bytes: int, body_marker: Optional[str]):
        self.host = host
        self.port = port
        self.path = path
        self.method = method
        self.timeout = timeout
        self.max_body_bytes = max_body_bytes
        self.body_marker = body_marker
        self.addresses: list = []
        self.sock = None
        self.tls_sock = None
        self.redirect_url: Optional[str] = None

    def close(self) -> None:
        for sock in (self.tls_sock, self.sock):
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass


class Check:
    name = "base"

    def run(self, ctx: ProbeContext) -> dict:
        raise NotImplementedError

    @staticmethod
    def failure(start: float, error: str, **extra) -> dict:
        return {"ok": False, "duration_ms": elapsed_ms(start), "error": error, **extra}
