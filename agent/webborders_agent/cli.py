from __future__ import annotations

import argparse
import json
import logging
import os
import random
import sys
import time

from webborders_agent import __version__
from webborders_agent.client import ApiClient, ApiError
from webborders_agent.location import detect_location
from webborders_agent.runner import run_all, summarize

logger = logging.getLogger("webborders_agent")
MIN_INTERVAL = 300
MAX_PENDING = 500


def _env_bool(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes", "on"}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="webborders-agent", description="WebBorders volunteer monitoring agent")
    parser.add_argument("--version", action="version", version=f"webborders-agent {__version__}")
    parser.add_argument("-v", "--verbose", action="store_true", help="verbose logging")
    sub = parser.add_subparsers(dest="command", required=True)

    def server_args(p):
        p.add_argument("--server", default=os.environ.get("WEBBORDERS_SERVER"), help="server URL (env WEBBORDERS_SERVER)")
        p.add_argument("--allow-insecure-server", action="store_true", default=_env_bool("WEBBORDERS_ALLOW_INSECURE_SERVER"),
                       help="allow a plain-http server URL (local development only)")

    run = sub.add_parser("run", help="measure approved targets on a schedule and submit results")
    server_args(run)
    run.add_argument("--key", default=os.environ.get("WEBBORDERS_AGENT_KEY"), help="agent key (env WEBBORDERS_AGENT_KEY)")
    run.add_argument("--once", action="store_true", help="run a single cycle and exit")
    run.add_argument("--concurrency", type=int, default=3, help="parallel measurements (1-5)")

    check = sub.add_parser("check", help="dry run: measure approved targets locally without submitting anything")
    server_args(check)
    check.add_argument("--service", help="only measure this service slug")
    check.add_argument("--json", action="store_true", help="print raw measurement JSON")

    sub.add_parser("detect-country", help="print the country code Cloudflare's trace endpoint reports for this network")
    return parser


def cmd_check(args) -> int:
    client = ApiClient(args.server, allow_insecure=args.allow_insecure_server)
    payload = client.public_targets()
    targets = [t for t in payload["targets"] if not args.service or t["service_slug"] == args.service]
    if not targets:
        print("No matching approved targets.", file=sys.stderr)
        return 1
    results = run_all(targets, timeout=payload.get("timeout_seconds", 10))
    if args.json:
        print(json.dumps(results, indent=2))
        return 0
    for m in results:
        print(f"{m['service_slug']:<22} {m['target_id']:<16} {m['total_ms']:>9.1f} ms  {summarize(m)}")
    return 0


def _submit(client: ApiClient, batch: list, max_batch: int) -> list:
    """Submit in chunks. Returns measurements that should be retried later."""
    retry = []
    for i in range(0, len(batch), max_batch):
        chunk = batch[i:i + max_batch]
        try:
            result = client.submit(chunk)
            logger.info("submitted %d: accepted %d, rejected %d", len(chunk), result["accepted"], len(result["rejected"]))
            for item in result["rejected"][:5]:
                logger.debug("rejected %s: %s", item["client_measurement_id"], item["reason"])
        except ApiError as exc:
            if exc.status in (401, 403):
                raise
            if exc.status == 429 or exc.status >= 500:
                retry.extend(chunk)
            logger.warning("submission failed: %s", exc)
        except OSError as exc:
            retry.extend(chunk)
            logger.warning("server unreachable: %s", exc)
    return retry[-MAX_PENDING:]


def cmd_run(args) -> int:
    if not args.key:
        print("An agent key is required (--key or WEBBORDERS_AGENT_KEY).", file=sys.stderr)
        return 2
    client = ApiClient(args.server, key=args.key, allow_insecure=args.allow_insecure_server)
    pending: list = []
    backoff = 60
    while True:
        interval = backoff
        try:
            tasks = client.tasks()
            interval = max(MIN_INTERVAL, int(tasks.get("interval_seconds", 900)))
            agent = tasks["agent"]
            logger.info("agent %s (%s, %s): measuring %d targets", agent["public_id"], agent["country"], agent["network_type"], len(tasks["targets"]))
            results = run_all(tasks["targets"], timeout=tasks.get("timeout_seconds", 10), concurrency=args.concurrency)
            pending = _submit(client, pending + results, int(tasks.get("max_batch", 50)))
            backoff = 60
        except ApiError as exc:
            if exc.status in (401, 403):
                logger.error("server refused this agent key: %s", exc.message)
                return 2
            logger.warning("could not fetch tasks: %s", exc)
            backoff = min(backoff * 2, 3600)
        except OSError as exc:
            logger.warning("server unreachable: %s", exc)
            backoff = min(backoff * 2, 3600)
        if args.once:
            return 0
        time.sleep(interval + random.uniform(0, interval * 0.1))


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        if args.command == "detect-country":
            location = detect_location()
            print(location["country"] if location else "unknown")
            return 0 if location else 1
        if not args.server:
            print("A server URL is required (--server or WEBBORDERS_SERVER).", file=sys.stderr)
            return 2
        return cmd_check(args) if args.command == "check" else cmd_run(args)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
