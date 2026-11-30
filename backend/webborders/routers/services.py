from collections import Counter, defaultdict
from datetime import datetime, timedelta
from typing import Literal, Optional

from fastapi import APIRouter, HTTPException, Query

from webborders import aggregation
from webborders.adapters.registry import active_slugs, get_adapters, service_states, targets_payload
from webborders.aggregation import STATUSES
from webborders.config import settings
from webborders.database import get_db
from webborders.geo import country_name, is_country
from webborders.timeutil import iso, utcnow

router = APIRouter(prefix="/api/v1", tags=["services"])
VantageQ = Literal["community", "datacenter"]


def adapter_or_404(slug: str):
    adapter = get_adapters().get(slug)
    if adapter is None:
        raise HTTPException(status_code=404, detail="Service not found")
    return adapter


def country_or_400(code: Optional[str]) -> Optional[str]:
    if code is None or code == "":
        return None
    code = code.upper()
    if not is_country(code):
        raise HTTPException(status_code=400, detail="Unknown country code")
    return code


def measurement_out(doc: dict) -> dict:
    return {
        "id": doc["_id"],
        "agent": doc["agent_public_id"],
        "service_slug": doc["service_slug"],
        "target_id": doc["target_id"],
        "country": doc["country"],
        "country_name": country_name(doc["country"]),
        "vantage": doc["vantage"],
        "network_type": doc["network_type"],
        "asn": doc.get("asn"),
        "started_at": iso(doc["started_at"]),
        "outcome": doc["outcome"],
        "failure_stage": doc.get("failure_stage"),
        "failure_reason": doc.get("failure_reason"),
        "flags": doc.get("flags", []),
        "total_ms": doc["total_ms"],
        "dns": doc.get("dns"),
        "tcp": doc.get("tcp"),
        "tls": doc.get("tls"),
        "http": doc.get("http"),
        "agent_version": doc.get("agent_version"),
    }


def vantage_summary(rows: list[dict], vantage: str) -> dict:
    selected = [r for r in rows if r["vantage"] == vantage]
    counts = Counter(r["status"] for r in selected)
    return {
        "countries_measured": len(selected),
        "counts": {s: counts.get(s, 0) for s in STATUSES},
        "samples": sum(r["samples"] for r in selected),
        "rows": [{k: r[k] for k in ("country", "country_name", "status", "confidence", "samples", "median_ms", "ok_ratio")} for r in selected]
        if vantage == "datacenter" else None,
    }


@router.get("/services")
async def list_services(
    q: Optional[str] = Query(None, max_length=80),
    category: Optional[str] = Query(None, max_length=32),
    kind: Optional[str] = Query(None, max_length=32),
):
    adapters = get_adapters()
    states = await service_states()
    by_service = defaultdict(list)
    for row in await aggregation.current_status():
        by_service[row["service_slug"]].append(row)
    items = []
    for slug, adapter in adapters.items():
        haystack = f"{adapter.name} {adapter.slug} {adapter.description} {adapter.category} {' '.join(adapter.tags)}".lower()
        if (q and q.lower().strip() not in haystack) or (category and adapter.category != category) or (kind and adapter.kind != kind):
            continue
        rows = by_service.get(slug, [])
        items.append({
            "slug": slug, "name": adapter.name, "category": adapter.category, "kind": adapter.kind,
            "description": adapter.description, "homepage": adapter.homepage, "tags": list(adapter.tags),
            "targets": len(adapter.targets), "active": states.get(slug, True),
            "community": vantage_summary(rows, "community"), "datacenter": vantage_summary(rows, "datacenter"),
        })
    return {
        "window_hours": settings.status_window_hours,
        "categories": sorted({a.category for a in adapters.values()}),
        "kinds": sorted({a.kind for a in adapters.values()}),
        "total": len(adapters),
        "items": items,
    }


@router.get("/services/{slug}")
async def service_detail(slug: str):
    adapter = adapter_or_404(slug)
    states = await service_states()
    rows = await aggregation.current_status(service=slug)
    since = utcnow() - timedelta(hours=settings.status_window_hours)
    failures = await aggregation.failure_breakdown(aggregation.base_match(since, slug))
    events = await get_db().alert_events.find({"service_slug": slug}).sort("observed_at", -1).limit(10).to_list(10)
    return {
        "service": {**adapter.to_dict(), "active": states.get(slug, True)},
        "window_hours": settings.status_window_hours,
        "status": {
            "community": sorted([r for r in rows if r["vantage"] == "community"], key=lambda r: r["country_name"]),
            "datacenter": sorted([r for r in rows if r["vantage"] == "datacenter"], key=lambda r: r["country_name"]),
        },
        "failures": failures,
        "recent_events": [{**{k: v for k, v in e.items() if k != "_id"}, "observed_at": iso(e["observed_at"])} for e in events],
    }


@router.get("/services/{slug}/history")
async def service_history(
    slug: str,
    country: Optional[str] = Query(None, max_length=2),
    vantage: VantageQ = "community",
    days: int = Query(7, ge=1, le=90),
):
    adapter_or_404(slug)
    bucket = aggregation.pick_bucket(days)
    series = await aggregation.history(slug, country_or_400(country), vantage, days, bucket)
    return {"service_slug": slug, "country": country_or_400(country), "vantage": vantage, "days": days, "bucket": bucket, "series": series}


@router.get("/services/{slug}/measurements")
async def service_measurements(
    slug: str,
    country: Optional[str] = Query(None, max_length=2),
    vantage: Optional[VantageQ] = None,
    outcome: Optional[Literal["ok", "partial", "failed"]] = None,
    limit: int = Query(25, ge=1, le=100),
    before: Optional[datetime] = None,
):
    adapter_or_404(slug)
    query: dict = {"service_slug": slug, "excluded": {"$ne": True}}
    if country:
        query["country"] = country_or_400(country)
    if vantage:
        query["vantage"] = vantage
    if outcome:
        query["outcome"] = outcome
    if before:
        query["started_at"] = {"$lt": before}
    docs = await get_db().measurements.find(query).sort("started_at", -1).limit(limit).to_list(limit)
    items = [measurement_out(d) for d in docs]
    return {"items": items, "next_before": items[-1]["started_at"] if len(items) == limit else None}


@router.get("/measurements/latest")
async def latest_measurements(limit: int = Query(20, ge=1, le=100), vantage: Optional[VantageQ] = None):
    query: dict = {"excluded": {"$ne": True}}
    if vantage:
        query["vantage"] = vantage
    docs = await get_db().measurements.find(query).sort("started_at", -1).limit(limit).to_list(limit)
    return {"items": [measurement_out(d) for d in docs]}


@router.get("/history")
async def global_history(
    service: Optional[str] = Query(None, max_length=64),
    country: Optional[str] = Query(None, max_length=2),
    vantage: VantageQ = "community",
    days: int = Query(7, ge=1, le=90),
):
    if service:
        adapter_or_404(service)
    code = country_or_400(country)
    bucket = aggregation.pick_bucket(days)
    series = await aggregation.history(service, code, vantage, days, bucket)
    query: dict = {"vantage": vantage, "observed_at": {"$gte": utcnow() - timedelta(days=days)}}
    if service:
        query["service_slug"] = service
    if code:
        query["country"] = code
    events = await get_db().alert_events.find(query).sort("observed_at", -1).limit(100).to_list(100)
    return {
        "service": service, "country": code, "vantage": vantage, "days": days, "bucket": bucket, "series": series,
        "events": [{**{k: v for k, v in e.items() if k != "_id"}, "observed_at": iso(e["observed_at"])} for e in events],
    }


@router.get("/map")
async def availability_map(service: Optional[str] = Query(None, max_length=64), vantage: VantageQ = "community"):
    if service:
        adapter_or_404(service)
    rows = await aggregation.current_status(service=service, vantage=vantage)
    countries = []
    if service:
        fields = ("country", "country_name", "status", "confidence", "samples", "ok", "partial", "failed", "agents", "median_ms", "ok_ratio", "last_at")
        countries = [{k: r[k] for k in fields} for r in rows]
    else:
        by_country = defaultdict(list)
        for r in rows:
            by_country[r["country"]].append(r)
        for code, items in by_country.items():
            counts = Counter(r["status"] for r in items)
            countries.append({
                "country": code, "country_name": country_name(code),
                "status": aggregation.overview_status([r["status"] for r in items]),
                "confidence": "corroborated" if all(r["confidence"] == "corroborated" for r in items) else "single_vantage",
                "samples": sum(r["samples"] for r in items), "agents": max(r["agents"] for r in items),
                "services": {s: counts.get(s, 0) for s in STATUSES},
                "median_ms": None, "last_at": max(r["last_at"] for r in items),
            })
    return {"service": service, "vantage": vantage, "window_hours": settings.status_window_hours, "countries": countries}


@router.get("/compare")
async def compare(
    services: str = Query(..., max_length=300, description="Comma-separated service slugs (max 4)"),
    countries: str = Query(..., max_length=60, description="Comma-separated ISO country codes (max 6)"),
    vantage: VantageQ = "community",
    days: int = Query(7, ge=1, le=30),
):
    slugs = [s.strip() for s in services.split(",") if s.strip()][:4]
    codes = [country_or_400(c.strip()) for c in countries.split(",") if c.strip()][:6]
    if not slugs or not codes:
        raise HTTPException(status_code=400, detail="Provide at least one service and one country")
    for slug in slugs:
        adapter_or_404(slug)
    bucket = aggregation.pick_bucket(days)
    current = {(r["service_slug"], r["country"]): r for r in await aggregation.current_status(vantage=vantage) if r["service_slug"] in slugs}
    items = []
    for slug in slugs:
        for code in codes:
            row = current.get((slug, code))
            items.append({
                "service_slug": slug, "service_name": get_adapters()[slug].name, "country": code,
                "country_name": country_name(code),
                "current": row or {"status": "insufficient_data", "samples": 0, "confidence": None, "median_ms": None, "ok_ratio": None, "agents": 0},
                "series": await aggregation.history(slug, code, vantage, days, bucket),
            })
    return {"vantage": vantage, "days": days, "bucket": bucket, "items": items}


@router.get("/targets")
async def approved_targets():
    """Every approved public endpoint agents may measure. Identical to what authenticated agents receive."""
    return {"targets": targets_payload(await active_slugs()), "timeout_seconds": settings.agent_timeout_seconds}
