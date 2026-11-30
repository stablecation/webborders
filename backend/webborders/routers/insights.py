import io
import json
import zipfile
from collections import Counter, defaultdict
from datetime import timedelta
from typing import Literal, Optional
from xml.sax.saxutils import escape

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

from webborders import METHODOLOGY_VERSION, __version__, aggregation, reference_agent
from webborders.adapters.registry import get_adapters
from webborders.aggregation import STATUSES
from webborders.config import settings
from webborders.database import get_db
from webborders.geo import COUNTRIES, country_name
from webborders.models import AgentDoc
from webborders.routers.services import country_or_400
from webborders.timeutil import iso, utcnow
from webborders.validation import DESCRIPTIONS as VALIDATOR_DESCRIPTIONS

router = APIRouter(prefix="/api/v1", tags=["insights"])

DOCS = {
    "readme": ("README", "README.md"),
    "contributing": ("Contributing guide", "CONTRIBUTING.md"),
    "architecture": ("Architecture", "ARCHITECTURE.md"),
    "security": ("Security policy", "SECURITY.md"),
    "roadmap": ("Roadmap", "ROADMAP.md"),
    "code-of-conduct": ("Code of conduct", "CODE_OF_CONDUCT.md"),
    "adapters": ("Writing a service adapter", "docs/ADAPTERS.md"),
    "agent": ("Monitoring agent", "docs/AGENT.md"),
    "api": ("REST API reference", "docs/API.md"),
    "methodology": ("Methodology", "docs/METHODOLOGY.md"),
    "self-hosting": ("Self-hosting", "docs/SELF_HOSTING.md"),
    "extending": ("Extension points", "docs/EXTENDING.md"),
    "contributor-tasks": ("Proposed contributor tasks", "docs/CONTRIBUTOR_TASKS.md"),
    "license": ("Apache License 2.0", "LICENSE"),
}


def _event_out(e: dict) -> dict:
    return {**{k: v for k, v in e.items() if k != "_id"}, "observed_at": iso(e["observed_at"])}


@router.get("/health")
async def health():
    await get_db().command("ping")
    return {"status": "ok", "version": __version__, "methodology_version": METHODOLOGY_VERSION,
            "server_time": iso(utcnow()), "reference_agent": reference_agent.status()}


@router.get("/stats")
async def stats():
    db = get_db()
    now = utcnow()
    day_ago = now - timedelta(hours=24)
    window = now - timedelta(hours=settings.status_window_hours)
    agents_online = Counter()
    async for doc in db.agents.find({"status": "active", "last_seen_at": {"$gte": day_ago}}, {"vantage": 1}):
        agents_online[doc["vantage"]] += 1
    countries = {}
    for vantage in ("community", "datacenter"):
        countries[vantage] = len(await db.measurements.distinct("country", {"vantage": vantage, "started_at": {"$gte": window}, "excluded": {"$ne": True}}))
    last = await db.measurements.find_one({"excluded": {"$ne": True}}, sort=[("started_at", -1)])
    return {
        "services_monitored": await db.services.count_documents({"active": True, "retired": False}),
        "agents_online": {"community": agents_online["community"], "datacenter": agents_online["datacenter"]},
        "countries_with_data": countries,
        "measurements_24h": await db.measurements.count_documents({"started_at": {"$gte": day_ago}, "excluded": {"$ne": True}}),
        "measurements_total": await db.measurements.count_documents({"excluded": {"$ne": True}}),
        "last_measurement_at": iso(last["started_at"]) if last else None,
        "window_hours": settings.status_window_hours,
        "demo_data": False,
    }


@router.get("/countries")
async def countries(q: Optional[str] = Query(None, max_length=60)):
    rows = await aggregation.current_status()
    by_country = defaultdict(lambda: {"community": [], "datacenter": []})
    for r in rows:
        by_country[r["country"]][r["vantage"]].append(r)
    online = Counter()
    async for doc in get_db().agents.find({"status": "active", "last_seen_at": {"$gte": utcnow() - timedelta(hours=24)}}, {"country": 1, "vantage": 1}):
        online[(doc["country"], doc["vantage"])] += 1
    items = []
    for code, meta in COUNTRIES.items():
        if q and q.lower() not in meta["name"].lower() and q.upper() != code:
            continue
        entry = {"code": code, "name": meta["name"], "continent": meta["continent"], "subregion": meta["subregion"]}
        for vantage in ("community", "datacenter"):
            vrows = by_country[code][vantage]
            entry[vantage] = {
                "agents_online": online[(code, vantage)],
                "samples": sum(r["samples"] for r in vrows),
                "services_with_status": sum(1 for r in vrows if r["status"] != "insufficient_data"),
                "status": aggregation.overview_status([r["status"] for r in vrows]),
            }
        items.append(entry)
    items.sort(key=lambda e: (-(e["community"]["samples"] + e["datacenter"]["samples"]), e["name"]))
    return {"window_hours": settings.status_window_hours, "items": items}


@router.get("/countries/{code}")
async def country_detail(code: str):
    code = country_or_400(code)
    rows = await aggregation.current_status(country=code)
    adapters = get_adapters()
    services = {"community": [], "datacenter": []}
    empty = {"status": "insufficient_data", "samples": 0, "agents": 0}
    fields = ("status", "samples", "confidence", "median_ms", "ok_ratio", "agents", "last_at", "ok", "partial", "failed")
    for vantage in services:
        found = {r["service_slug"]: r for r in rows if r["vantage"] == vantage}
        for slug, adapter in adapters.items():
            row = found.get(slug) or empty
            services[vantage].append({"service_slug": slug, "service_name": adapter.name, "category": adapter.category, **{k: row.get(k) for k in fields}})
    agents = Counter()
    online = {"country": code, "status": "active", "last_seen_at": {"$gte": utcnow() - timedelta(hours=24)}}
    async for doc in get_db().agents.find(online, {"vantage": 1, "network_type": 1}):
        agents[(doc["vantage"], doc["network_type"])] += 1
    events = await get_db().alert_events.find({"country": code}).sort("observed_at", -1).limit(10).to_list(10)
    return {
        "country": {"code": code, **{k: COUNTRIES[code][k] for k in ("name", "continent", "subregion")}},
        "window_hours": settings.status_window_hours,
        "services": services,
        "agents_online": [{"vantage": v, "network_type": n, "count": c} for (v, n), c in sorted(agents.items())],
        "recent_events": [_event_out(e) for e in events],
    }


@router.get("/coverage")
async def coverage():
    """Public contributor dashboard. Pseudonymous agent ids only; no owners, labels, IPs or exact timestamps."""
    docs = await get_db().agents.find({"status": {"$ne": "revoked"}}).sort("last_seen_at", -1).limit(500).to_list(500)
    agents = [AgentDoc.from_mongo(d).public_view() for d in docs]
    by_country = defaultdict(lambda: {"agents": 0, "online": 0, "accepted": 0, "network_types": Counter()})
    for a in agents:
        entry = by_country[(a["country"], a["vantage"])]
        entry["agents"] += 1
        entry["online"] += int(a["online"] and a["status"] == "active")
        entry["accepted"] += a["accepted_count"]
        entry["network_types"][a["network_type"]] += 1
    countries_out = [
        {"country": c, "country_name": country_name(c), "vantage": v, "agents": e["agents"], "online": e["online"],
         "accepted_measurements": e["accepted"], "network_types": dict(e["network_types"])}
        for (c, v), e in sorted(by_country.items(), key=lambda kv: -kv[1]["accepted"])
    ]
    return {
        "totals": {
            "agents": len(agents),
            "online": sum(1 for a in agents if a["online"] and a["status"] == "active"),
            "community_countries": len({a["country"] for a in agents if a["vantage"] == "community"}),
            "accepted_measurements": sum(a["accepted_count"] for a in agents),
        },
        "countries": countries_out,
        "agents": agents,
    }


@router.get("/alerts")
async def list_alerts(
    service: Optional[str] = Query(None, max_length=64),
    country: Optional[str] = Query(None, max_length=2),
    vantage: Optional[Literal["community", "datacenter"]] = None,
    limit: int = Query(50, ge=1, le=200),
):
    query: dict = {}
    if service:
        query["service_slug"] = service
    if country:
        query["country"] = country_or_400(country)
    if vantage:
        query["vantage"] = vantage
    events = await get_db().alert_events.find(query).sort("observed_at", -1).limit(limit).to_list(limit)
    return {"items": [_event_out(e) for e in events]}


@router.get("/alerts/rss", response_class=Response)
async def alerts_rss():
    """Links use the operator-configured origin only; Host and X-Forwarded-* headers are never trusted."""
    base = settings.public_base_url
    if not base:
        raise HTTPException(status_code=503, detail="The RSS feed is disabled until the operator sets PUBLIC_BASE_URL")
    events = await get_db().alert_events.find({}).sort("observed_at", -1).limit(50).to_list(50)
    items = []
    for e in events:
        title = f"{e['service_name']} in {e['country_name']} ({e['vantage']}): {e['from_status']} → {e['to_status']}"
        link = f"{base}/services/{e['service_slug']}"
        items.append(
            f"<item><title>{escape(title)}</title><link>{escape(link)}</link>"
            f"<guid isPermaLink=\"false\">{escape(e['event_id'])}</guid>"
            f"<pubDate>{e['observed_at'].strftime('%a, %d %b %Y %H:%M:%S +0000')}</pubDate>"
            f"<description>{escape(e['observation'] + ' ' + e['disclaimer'])}</description></item>"
        )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
        f"<title>WebBorders availability changes</title><link>{escape(base)}/alerts</link>"
        "<description>Significant availability changes observed by WebBorders agents. Observations, not explanations.</description>"
        + "".join(items) + "</channel></rss>"
    )
    return Response(content=xml, media_type="application/rss+xml; charset=utf-8")


@router.get("/methodology")
async def methodology():
    return {
        "version": METHODOLOGY_VERSION,
        "status_window_hours": settings.status_window_hours,
        "min_samples": settings.min_samples,
        "available_ratio": settings.available_ratio,
        "unreachable_ratio": settings.unreachable_ratio,
        "min_corroborating_owners": settings.min_corroborating_owners,
        "slow_threshold_ms": settings.slow_threshold_ms,
        "agent_interval_seconds": settings.agent_interval_seconds,
        "agent_timeout_seconds": settings.agent_timeout_seconds,
        "agent_max_measurements_per_hour": settings.agent_max_measurements_per_hour,
        "max_measurement_age_hours": settings.max_measurement_age_hours,
        "validators": VALIDATOR_DESCRIPTIONS,
        "statuses": list(STATUSES),
        "data_license": settings.data_license,
    }


@router.get("/data-quality")
async def data_quality(days: int = Query(14, ge=1, le=90)):
    db = get_db()
    start = (utcnow() - timedelta(days=days - 1)).date().isoformat()
    stats = await db.ingestion_stats.find({"_id": {"$gte": start}}).sort("_id", 1).to_list(days)
    daily = [{"day": s["_id"], "accepted": s.get("accepted", 0), "rejected": s.get("rejected", {}), "flags": s.get("flags", {})} for s in stats]
    rejected_totals, flag_totals = Counter(), Counter()
    for d in daily:
        rejected_totals.update(d["rejected"])
        flag_totals.update(d["flags"])
    trust = Counter()
    async for doc in db.agents.find({}, {"trust": 1, "status": 1}):
        trust[f"{doc['status']}:{doc['trust']}"] += 1
    return {
        "days": days,
        "daily": daily,
        "totals": {"accepted": sum(d["accepted"] for d in daily), "rejected": dict(rejected_totals), "flags": dict(flag_totals)},
        "agents_by_status_and_trust": dict(trust),
        "excluded_measurements": await db.measurements.count_documents({"excluded": True}),
    }


@router.get("/docs")
async def list_docs():
    return {"items": [{"name": name, "title": title, "path": path} for name, (title, path) in DOCS.items()]}


@router.get("/docs/{name}")
async def get_doc(name: str):
    if name not in DOCS:
        raise HTTPException(status_code=404, detail="Document not found")
    title, path = DOCS[name]
    file = settings.docs_root / path
    if not file.is_file():
        raise HTTPException(status_code=404, detail="Document not available in this deployment")
    return {"name": name, "title": title, "path": path, "content": file.read_text(encoding="utf-8")}


@router.get("/contributor-tasks")
async def contributor_tasks():
    file = settings.docs_root / "docs" / "contributor-tasks.json"
    if not file.is_file():
        raise HTTPException(status_code=404, detail="Task list not available in this deployment")
    return json.loads(file.read_text(encoding="utf-8"))


@router.get("/downloads/agent.zip")
async def download_agent():
    """The agent's source as served by this instance, so volunteers can install it before a public release exists."""
    root = settings.docs_root / "agent"
    if not root.is_dir():
        raise HTTPException(status_code=404, detail="Agent source not bundled with this deployment")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(root.rglob("*")):
            relative = path.relative_to(root)
            if path.is_file() and "__pycache__" not in relative.parts and not relative.parts[0].endswith(".egg-info") and path.suffix != ".pyc":
                archive.write(path, str(relative))
        license_file = settings.docs_root / "LICENSE"
        if license_file.is_file():
            archive.write(license_file, "LICENSE")
    return Response(content=buffer.getvalue(), media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="webborders-agent-{__version__}.zip"'})
