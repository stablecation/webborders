from datetime import datetime, timedelta
from typing import Optional

from webborders.config import settings
from webborders.database import get_db
from webborders.geo import country_name
from webborders.timeutil import iso, utcnow

STATUSES = ("available", "partial", "unreachable", "insufficient_data")
BUCKETS = {"hour": timedelta(hours=1), "day": timedelta(days=1)}
PHASE_FIELDS = {"dns_ms": "$dns.duration_ms", "tcp_ms": "$tcp.duration_ms", "tls_ms": "$tls.duration_ms", "http_ms": "$http.duration_ms"}


def _count(outcome: str) -> dict:
    return {"$sum": {"$cond": [{"$eq": ["$outcome", outcome]}, 1, 0]}}


def _median(path: str) -> dict:
    return {"$median": {"input": path, "method": "approximate"}}


def _round(value) -> Optional[float]:
    return round(float(value), 1) if isinstance(value, (int, float)) else None


def base_match(since: datetime, service=None, country=None, vantage=None) -> dict:
    match = {"started_at": {"$gte": since}, "excluded": {"$ne": True}}
    if service:
        match["service_slug"] = service
    if country:
        match["country"] = country
    if vantage:
        match["vantage"] = vantage
    return match


def _group(group_id, with_phases: bool = False) -> dict:
    group = {
        "_id": group_id,
        "samples": {"$sum": 1},
        "ok": _count("ok"),
        "partial": _count("partial"),
        "failed": _count("failed"),
        "agents": {"$addToSet": "$agent_id"},
        "owners": {"$addToSet": "$owner_key"},
        "median_ms": _median("$total_ms"),
        "last_at": {"$max": "$started_at"},
    }
    if with_phases:
        group.update({name: _median(path) for name, path in PHASE_FIELDS.items()})
    return {"$group": group}


def derive(row: dict) -> dict:
    samples = row["samples"]
    ok_ratio = row["ok"] / samples if samples else None
    if samples < settings.min_samples:
        status = "insufficient_data"
    elif ok_ratio >= settings.available_ratio:
        status = "available"
    elif row["failed"] / samples >= settings.unreachable_ratio:
        status = "unreachable"
    else:
        status = "partial"
    row["status"] = status
    row["confidence"] = "corroborated" if row.get("owners", 0) >= settings.min_corroborating_owners else "single_vantage"
    row["ok_ratio"] = round(ok_ratio, 4) if ok_ratio is not None else None
    if "country" in row:
        row["country_name"] = country_name(row["country"])
    return row


def _row(raw: dict, keys: tuple[str, ...]) -> dict:
    row = {k: raw["_id"][k] for k in keys}
    row.update(
        samples=raw["samples"], ok=raw["ok"], partial=raw["partial"], failed=raw["failed"],
        agents=len(raw["agents"]), owners=len(raw["owners"]),
        median_ms=_round(raw["median_ms"]), last_at=iso(raw["last_at"]),
    )
    return row


async def grouped(match: dict, keys: tuple[str, ...]) -> list[dict]:
    pipeline = [{"$match": match}, _group({k: f"${k}" for k in keys})]
    raw_rows = await get_db().measurements.aggregate(pipeline).to_list(None)
    return [derive(_row(r, keys)) for r in raw_rows]


async def current_status(service=None, country=None, vantage=None) -> list[dict]:
    since = utcnow() - timedelta(hours=settings.status_window_hours)
    return await grouped(base_match(since, service, country, vantage), ("service_slug", "country", "vantage"))


def overview_status(statuses: list[str]) -> str:
    known = [s for s in statuses if s != "insufficient_data"]
    if not known:
        return "insufficient_data"
    if all(s == "available" for s in known):
        return "available"
    if all(s == "unreachable" for s in known):
        return "unreachable"
    return "partial"


def bucket_range(now: datetime, bucket: str, count: int) -> datetime:
    if bucket == "hour":
        end = now.replace(minute=0, second=0, microsecond=0)
    else:
        end = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return end - BUCKETS[bucket] * (count - 1)


def pick_bucket(days: int) -> str:
    return "hour" if days <= 3 else "day"


async def history(service=None, country=None, vantage=None, days: int = 7, bucket: str = "day") -> list[dict]:
    count = days * 24 if bucket == "hour" else days
    start = bucket_range(utcnow(), bucket, count)
    pipeline = [
        {"$match": base_match(start, service, country, vantage)},
        _group({"$dateTrunc": {"date": "$started_at", "unit": bucket}}, with_phases=True),
    ]
    rows = {iso(r["_id"]): r for r in await get_db().measurements.aggregate(pipeline).to_list(None)}
    series = []
    for i in range(count):
        key = iso(start + BUCKETS[bucket] * i)
        raw = rows.get(key)
        if raw is None:
            series.append({"t": key, "samples": 0, "ok": 0, "partial": 0, "failed": 0, "agents": 0, "ok_ratio": None,
                           "median_ms": None, **{name: None for name in PHASE_FIELDS}})
            continue
        series.append({
            "t": key, "samples": raw["samples"], "ok": raw["ok"], "partial": raw["partial"], "failed": raw["failed"],
            "agents": len(raw["agents"]), "ok_ratio": round(raw["ok"] / raw["samples"], 4),
            "median_ms": _round(raw["median_ms"]), **{name: _round(raw[name]) for name in PHASE_FIELDS},
        })
    return series


async def failure_breakdown(match: dict, limit: int = 10) -> list[dict]:
    pipeline = [
        {"$match": {**match, "outcome": {"$ne": "ok"}}},
        {"$group": {"_id": {"stage": "$failure_stage", "reason": "$failure_reason", "vantage": "$vantage"}, "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": limit},
    ]
    rows = await get_db().measurements.aggregate(pipeline).to_list(None)
    return [{**r["_id"], "count": r["count"]} for r in rows]


async def export_rows(service=None, country=None, vantage=None, days: int = 30, granularity: str = "day") -> list[dict]:
    count = days * 24 if granularity == "hour" else days
    start = bucket_range(utcnow(), granularity, count)
    keys = ("service_slug", "country", "vantage")
    group_id = {"bucket": {"$dateTrunc": {"date": "$started_at", "unit": granularity}}, **{k: f"${k}" for k in keys}}
    sort = {"$sort": {"_id.bucket": 1, "_id.service_slug": 1, "_id.country": 1}}
    pipeline = [{"$match": base_match(start, service, country, vantage)}, _group(group_id), sort]
    out = []
    for raw in await get_db().measurements.aggregate(pipeline).to_list(None):
        row = derive(_row(raw, keys))
        out.append({
            "period_start": iso(raw["_id"]["bucket"]), "granularity": granularity,
            "service_slug": row["service_slug"], "country": row["country"], "country_name": row["country_name"],
            "vantage": row["vantage"], "status": row["status"], "confidence": row["confidence"],
            "samples": row["samples"], "ok": row["ok"], "partial": row["partial"], "failed": row["failed"],
            "ok_ratio": row["ok_ratio"], "median_total_ms": row["median_ms"], "agents": row["agents"],
        })
    return out
