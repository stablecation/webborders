from __future__ import annotations

import errno
import socket
import time

from webborders_agent.checks.base import Check, ProbeContext, elapsed_ms

_UNREACHABLE = {errno.ENETUNREACH, errno.EHOSTUNREACH, 10051, 10065}


class TCPCheck(Check):
    name = "tcp"

    def run(self, ctx: ProbeContext) -> dict:
        address = ctx.addresses[0]
        start = time.perf_counter()
        try:
            ctx.sock = socket.create_connection((address, ctx.port), timeout=ctx.timeout)
        except socket.timeout:
            return self.failure(start, "timeout", address=address, port=ctx.port)
        except ConnectionRefusedError:
            return self.failure(start, "refused", address=address, port=ctx.port)
        except ConnectionResetError:
            return self.failure(start, "reset", address=address, port=ctx.port)
        except OSError as exc:
            error = "unreachable" if exc.errno in _UNREACHABLE else "other"
            return self.failure(start, error, address=address, port=ctx.port)
        return {"ok": True, "duration_ms": elapsed_ms(start), "address": address, "port": ctx.port, "error": None}
