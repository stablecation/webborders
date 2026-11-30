import asyncio
import logging
import uuid
from collections import Counter, defaultdict
from datetime import timedelta

from pymongo.errors import BulkWriteError

from webborders import alerts, rate_limit
from webborders.adapters.registry import active_slugs, get_adapters
from webborders.classification import classify
from webborders.config import settings
from webborders.database import get_db
from webborders.models import AgentDoc, SubmissionIn
from webborders.timeutil import as_utc, utcnow
from webborders.validation import ValidationContext, collect_flags, run_validators

logger = logging.getLogger(__name__)
_background: set[asyncio.Task] = set()


class SubmissionRateLimited(Exception):
    pass


def _phase(value):
    return value.model_dump() if value is not None else None


async def record_stats(accepted: int, rejected: Counter, flags: Counter) -> None:
    increments = {"accepted": accepted}
    increments.update({f"rejected.{reason}": count for reason, count in rejected.items()})
    increments.update({f"flags.{flag}": count for flag, count in flags.items()})
    await get_db().ingestion_stats.update_one({"_id": utcnow().date().isoformat()}, {"$inc": increments}, upsert=True)


async def ingest(agent: AgentDoc, submission: SubmissionIn) -> dict:
    db = get_db()
    now = utcnow()
    measurements = submission.measurements
    if not await rate_limit.hit(f"agent-hour:{agent.id}", settings.agent_max_measurements_per_hour, 3600, len(measurements)):
        await record_stats(0, Counter({"rate_limit": len(measurements)}), Counter())
        raise SubmissionRateLimited()

    adapters = get_adapters()
    ctx = ValidationContext(now=now, adapters=adapters, active_slugs=await active_slugs())
    ids = [m.client_measurement_id for m in measurements]
    existing_ids = set(await db.measurements.distinct(
        "client_measurement_id", {"agent_id": agent.id, "client_measurement_id": {"$in": ids}}))
    gap = timedelta(seconds=settings.agent_interval_seconds // 2)
    earliest = min(as_utc(m.started_at) for m in measurements) - gap
    recent_by_target = defaultdict(list)
    async for doc in db.measurements.find({"agent_id": agent.id, "started_at": {"$gte": earliest}}, {"target_id": 1, "service_slug": 1, "started_at": 1}):
        recent_by_target[(doc["service_slug"], doc["target_id"])].append(doc["started_at"])

    docs, rejected, seen = [], [], set()
    for m in measurements:
        started_at = as_utc(m.started_at)
        target_key = (m.service_slug, m.target_id)
        reason = run_validators(m, ctx)
        if not reason and (m.client_measurement_id in existing_ids or m.client_measurement_id in seen):
            reason = "duplicate"
        if not reason and any(abs(started_at - t) < gap for t in recent_by_target[target_key]):
            reason = "too_frequent"
        if reason:
            rejected.append({"client_measurement_id": m.client_measurement_id, "reason": reason})
            continue
        seen.add(m.client_measurement_id)
        recent_by_target[target_key].append(started_at)
        outcome, stage, failure = classify(m, adapters[m.service_slug].target(m.target_id), settings.slow_threshold_ms)
        docs.append({
            "_id": str(uuid.uuid4()),
            "agent_id": agent.id,
            "agent_public_id": agent.public_id,
            "owner_key": agent.owner_id or "reference",
            "client_measurement_id": m.client_measurement_id,
            "service_slug": m.service_slug,
            "target_id": m.target_id,
            "country": agent.country,
            "network_type": agent.network_type,
            "vantage": agent.vantage,
            "asn": agent.asn,
            "agent_version": submission.agent_version,
            "started_at": started_at,
            "received_at": now,
            "dns": _phase(m.dns),
            "tcp": _phase(m.tcp),
            "tls": _phase(m.tls),
            "http": _phase(m.http),
            "total_ms": m.total_ms,
            "outcome": outcome,
            "failure_stage": stage,
            "failure_reason": failure,
            "flags": collect_flags(m),
            "excluded": agent.status != "active",
        })

    if docs:
        try:
            await db.measurements.insert_many(docs, ordered=False)
        except BulkWriteError as exc:
            failed_indexes = {e["index"] for e in exc.details.get("writeErrors", [])}
            for index in sorted(failed_indexes, reverse=True):
                rejected.append({"client_measurement_id": docs[index]["client_measurement_id"], "reason": "duplicate"})
                docs.pop(index)

    await _update_agent(agent, len(docs), len(rejected), now)
    await record_stats(len(docs), Counter(r["reason"] for r in rejected), Counter(f for d in docs for f in d["flags"]))
    keys = {(d["service_slug"], d["country"], d["vantage"]) for d in docs}
    if keys:
        task = asyncio.create_task(alerts.evaluate_safe(keys))
        _background.add(task)
        task.add_done_callback(_background.discard)
    return {"accepted": len(docs), "rejected": rejected, "server_time": now.isoformat()}


async def _update_agent(agent: AgentDoc, accepted: int, rejected: int, now) -> None:
    db = get_db()
    await db.agents.update_one(
        {"_id": agent.id},
        {"$inc": {"accepted_count": accepted, "rejected_count": rejected}, "$set": {"last_seen_at": now}},
    )
    if agent.trust == "probation" and agent.accepted_count + accepted >= 100 and agent.created_at <= now - timedelta(days=7):
        await db.agents.update_one({"_id": agent.id, "trust": "probation"}, {"$set": {"trust": "established"}})
