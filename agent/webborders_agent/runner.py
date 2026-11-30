from __future__ import annotations

import concurrent.futures
import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Optional

from webborders_agent.checks import DEFAULT_CHAIN, ProbeContext
from webborders_agent.checks.base import elapsed_ms
from webborders_agent.checks.http_check import REDIRECT_CODES
from webborders_agent.safety import UnsafeTarget, parse_target_url

logger = logging.getLogger("webborders_agent")
MAX_REDIRECTS = 3
MAX_CONCURRENCY = 5


def _run_chain(url: str, target: dict, timeout: float, chain) -> tuple[dict, ProbeContext]:
    host, port, path = parse_target_url(url)
    ctx = ProbeContext(host, port, path, target.get("method", "GET"), timeout,
                       int(target.get("max_body_bytes", 262_144)), target.get("body_marker"))
    phases: dict = {}
    try:
        for check in chain:
            result = check.run(ctx)
            phases[check.name] = result
            if not result["ok"]:
                break
    finally:
        ctx.close()
    return phases, ctx


def measure_target(target: dict, timeout: float = 10.0, chain=None) -> Optional[dict]:
    """Measure one approved target. Returns None (and measures nothing) if the target is unsafe."""
    chain = chain or DEFAULT_CHAIN
    allowed_hosts = {h.lower() for h in target.get("allow_redirect_hosts") or []}
    started_at = datetime.now(timezone.utc)
    t0 = time.perf_counter()
    url = target["url"]
    followed: list = []
    try:
        for hop in range(MAX_REDIRECTS + 1):
            phases, ctx = _run_chain(url, target, timeout, chain)
            http = phases.get("http")
            can_follow = (
                http is not None and http.get("ok") and http.get("status_code") in REDIRECT_CODES
                and ctx.redirect_url and http.get("redirect_host") in allowed_hosts and hop < MAX_REDIRECTS
            )
            if not can_follow:
                break
            try:
                parse_target_url(ctx.redirect_url)
            except UnsafeTarget:
                break
            followed.append(http["redirect_host"])
            url = ctx.redirect_url
    except UnsafeTarget as exc:
        logger.warning("refusing unsafe target %s: %s", target.get("url"), exc)
        return None
    if followed and "http" in phases:
        phases["http"]["redirects"] = followed
    return {
        "client_measurement_id": str(uuid.uuid4()),
        "service_slug": target["service_slug"],
        "target_id": target["target_id"],
        "started_at": started_at.isoformat(),
        **phases,
        "total_ms": elapsed_ms(t0),
    }


def run_all(targets: list, timeout: float = 10.0, concurrency: int = 3) -> list:
    workers = max(1, min(int(concurrency), MAX_CONCURRENCY))
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(lambda t: measure_target(t, timeout), targets))
    return [r for r in results if r is not None]


def summarize(measurement: dict) -> str:
    for stage in ("dns", "tcp", "tls", "http"):
        phase = measurement.get(stage)
        if phase is None:
            return f"stopped before {stage}"
        if not phase["ok"]:
            return f"{stage} failed ({phase.get('error')})"
    http = measurement["http"]
    marker = "" if http.get("marker_found") in (None, True) else ", expected content missing"
    return f"HTTP {http['status_code']}{marker}"
