"""Detects significant availability changes and notifies the public feed and webhooks."""
import asyncio
import json
import logging
import time
import uuid
from datetime import timedelta

from pymongo import ReturnDocument

from webborders import __version__, aggregation
from webborders.adapters.registry import get_adapters
from webborders.config import settings
from webborders.database import get_db
from webborders.geo import country_name
from webborders.net_safety import post_json
from webborders.security import sign_payload
from webborders.timeutil import iso, utcnow

logger = logging.getLogger(__name__)
SIGNIFICANT = {"available", "partial", "unreachable"}
STAGE_TEXT = {"dns": "DNS resolution", "tcp": "TCP connection", "tls": "TLS handshake", "http": "HTTP response", "performance": "response time"}
DISCLAIMER = (
    "Observation only. A status change does not by itself explain its cause: outages, routing problems, "
    "misconfiguration and deliberate interference can look identical from a single vantage point."
)
_background: set[asyncio.Task] = set()


def _observation(row: dict, top_failure) -> str:
    text = (
        f"In the last {settings.status_window_hours}h, {row['ok']} of {row['samples']} measurements from "
        f"{row['agents']} agent(s) fully succeeded, {row['partial']} were partial and {row['failed']} failed."
    )
    if top_failure:
        text += f" Most common problem: {STAGE_TEXT.get(top_failure['stage'], top_failure['stage'])} ({top_failure['reason']})."
    return text


def event_public(event: dict) -> dict:
    out = {k: v for k, v in event.items() if k != "_id"}
    out["observed_at"] = iso(event["observed_at"])
    return out


async def evaluate(keys: set[tuple[str, str, str]]) -> None:
    db = get_db()
    for slug, country, vantage in keys:
        rows = await aggregation.current_status(service=slug, country=country, vantage=vantage)
        row = rows[0] if rows else None
        status = row["status"] if row else "insufficient_data"
        before = await db.status_snapshots.find_one_and_update(
            {"service_slug": slug, "country": country, "vantage": vantage},
            {"$set": {"status": status, "updated_at": utcnow()}},
            upsert=True,
            return_document=ReturnDocument.BEFORE,
        )
        previous = before["status"] if before else None
        if row is None or previous is None or previous == status or not {previous, status} <= SIGNIFICANT:
            continue
        since = utcnow() - timedelta(hours=settings.status_window_hours)
        failures = await aggregation.failure_breakdown(aggregation.base_match(since, slug, country, vantage), limit=1)
        top_failure = failures[0] if failures else None
        adapter = get_adapters().get(slug)
        event = {
            "_id": str(uuid.uuid4()),
            "event_id": None,
            "type": "availability_change",
            "service_slug": slug,
            "service_name": adapter.name if adapter else slug,
            "country": country,
            "country_name": country_name(country),
            "vantage": vantage,
            "from_status": previous,
            "to_status": status,
            "confidence": row["confidence"],
            "observed_at": utcnow(),
            "window_hours": settings.status_window_hours,
            "samples": row["samples"],
            "ok": row["ok"],
            "partial": row["partial"],
            "failed": row["failed"],
            "agents": row["agents"],
            "top_failure": top_failure,
            "observation": _observation(row, top_failure),
            "disclaimer": DISCLAIMER,
        }
        event["event_id"] = event["_id"]
        await db.alert_events.insert_one(event)
        await dispatch(event)


async def evaluate_safe(keys) -> None:
    try:
        await evaluate(keys)
    except Exception:
        logger.exception("alert evaluation failed")


def _matches(hook: dict, event: dict) -> bool:
    return (
        (not hook.get("service_slugs") or event["service_slug"] in hook["service_slugs"])
        and (not hook.get("countries") or event["country"] in hook["countries"])
        and (not hook.get("vantages") or event["vantage"] in hook["vantages"])
    )


async def dispatch(event: dict) -> None:
    async for hook in get_db().webhooks.find({"active": True}):
        if _matches(hook, event):
            task = asyncio.create_task(deliver(hook, "availability_change", event_public(event)))
            _background.add(task)
            task.add_done_callback(_background.discard)


async def deliver(hook: dict, event_type: str, payload: dict) -> dict:
    delivery_id = str(uuid.uuid4())
    body = json.dumps({"type": event_type, "delivery_id": delivery_id, "data": payload}, separators=(",", ":")).encode("utf-8")
    timestamp = str(int(time.time()))
    headers = {
        "Content-Type": "application/json",
        "User-Agent": f"WebBorders-Webhooks/{__version__}",
        "X-WebBorders-Event": event_type,
        "X-WebBorders-Delivery": delivery_id,
        "X-WebBorders-Timestamp": timestamp,
        "X-WebBorders-Signature": "sha256=" + sign_payload(hook["secret"], timestamp, body),
    }
    status, error = await asyncio.to_thread(post_json, hook["url"], body, headers, 5.0, settings.allow_http_webhooks)
    ok = status is not None and 200 <= status < 300
    now = utcnow()
    db = get_db()
    record = {"_id": delivery_id, "webhook_id": hook["_id"], "event_type": event_type, "status_code": status, "ok": ok, "error": error, "attempted_at": now}
    await db.webhook_deliveries.insert_one(record)
    update = {"$set": {"last_delivery_at": now, "last_status": "ok" if ok else (error or f"http_{status}")}}
    if ok:
        update["$set"]["failure_count"] = 0
    else:
        update["$inc"] = {"failure_count": 1}
    updated = await db.webhooks.find_one_and_update({"_id": hook["_id"]}, update, return_document=ReturnDocument.AFTER)
    if updated and updated.get("failure_count", 0) >= 10:
        await db.webhooks.update_one({"_id": hook["_id"]}, {"$set": {"active": False}})
    return {"id": delivery_id, "ok": ok, "status_code": status, "error": error, "attempted_at": iso(now)}
