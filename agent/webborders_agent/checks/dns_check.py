from __future__ import annotations

import concurrent.futures
import socket
import time

from webborders_agent.checks.base import Check, ProbeContext, elapsed_ms
from webborders_agent.safety import is_public_ip

_NXDOMAIN = {getattr(socket, "EAI_NONAME", -2), getattr(socket, "EAI_NODATA", -5), 11001}
_SERVFAIL = {getattr(socket, "EAI_AGAIN", -3), 11002}
_NO_ANSWER = {11004}


def _resolve(host: str, port: int, timeout: float):
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    try:
        future = executor.submit(socket.getaddrinfo, host, port, 0, socket.SOCK_STREAM)
        return future.result(timeout=timeout)
    finally:
        executor.shutdown(wait=False)


def gai_error(exc: socket.gaierror) -> str:
    if exc.errno in _NXDOMAIN:
        return "nxdomain"
    if exc.errno in _SERVFAIL:
        return "servfail"
    if exc.errno in _NO_ANSWER:
        return "no_answer"
    return "other"


class DNSCheck(Check):
    """Resolves the target with the system resolver, exactly as a normal user's browser would."""

    name = "dns"

    def run(self, ctx: ProbeContext) -> dict:
        start = time.perf_counter()
        try:
            infos = _resolve(ctx.host, ctx.port, ctx.timeout)
        except concurrent.futures.TimeoutError:
            return self.failure(start, "timeout")
        except socket.gaierror as exc:
            return self.failure(start, gai_error(exc))
        except OSError:
            return self.failure(start, "other")
        addresses = list(dict.fromkeys(info[4][0] for info in infos))[:16]
        public = [a for a in addresses if is_public_ip(a)]
        # Never connect to private answers: they may point into the volunteer's own network.
        ctx.addresses = sorted(public, key=lambda a: ":" in a)
        error = None if public else ("private_address" if addresses else "no_answer")
        return {
            "ok": bool(public),
            "duration_ms": elapsed_ms(start),
            "addresses": addresses,
            "private_answer": len(public) != len(addresses),
            "error": error,
        }
