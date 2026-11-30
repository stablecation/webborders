import re
from collections import Counter
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from webborders.adapters.registry import get_adapters
from webborders.config import settings
from webborders.database import get_db
from webborders.deps import require_admin, require_web_client
from webborders.models import AgentDoc, ServiceToggleIn, SuspendIn
from webborders.security import request_client, server_rewrote_peer
from webborders.timeutil import iso, utcnow

router = APIRouter(prefix="/api/v1/admin", tags=["admin"], dependencies=[Depends(require_admin)])
mutating = [Depends(require_web_client)]
SPOOF_PROBE_ADDRESS = "203.0.113.250"  # TEST-NET-3: never a real client, so seeing it means a forged header was believed


@router.get("/overview")
async def overview():
    db = get_db()
    agents = Counter()
    async for doc in db.agents.find({}, {"status": 1}):
        agents[doc["status"]] += 1
    return {
        "users": await db.users.count_documents({}),
        "agents": dict(agents),
        "webhooks": await db.webhooks.count_documents({}),
        "measurements": await db.measurements.count_documents({}),
        "excluded_measurements": await db.measurements.count_documents({"excluded": True}),
        "alert_events": await db.alert_events.count_documents({}),
    }


@router.get("/deployment-check")
async def deployment_check(request: Request):
    """How this request's client address was resolved, so operators can verify their proxy topology."""
    client = request_client(request)
    forwarded = [entry.strip() for entry in ",".join(request.headers.getlist("x-forwarded-for")).split(",") if entry.strip()]
    rewritten = server_rewrote_peer(request)
    notes = settings.deployment_notes()
    if rewritten:
        notes.append("The ASGI server replaced the connecting address from forwarded headers before WebBorders could check it "
                     "against TRUSTED_PROXIES. Such requests are not attributed to any address and share one rate-limit identity. "
                     "Start uvicorn with --no-proxy-headers so that only WebBorders interprets forwarded headers.")
    return {
        "client": {
            "resolved": client.ip, "source": client.source, "reason": client.reason,
            "peer": request.client.host if request.client and not rewritten else None, "forwarded_for": forwarded,
            "server_rewrote_peer": rewritten,
            "probe_address": SPOOF_PROBE_ADDRESS, "spoofable": client.ip == SPOOF_PROBE_ADDRESS,
        },
        "config": {
            "trusted_proxies": [str(network) for network in settings.trusted_proxies],
            "trusted_proxy_hops": settings.trusted_proxy_hops,
            "public_base_url": settings.public_base_url or None,
            "cookie_secure": settings.cookie_secure,
            "hsts_max_age": settings.hsts_max_age,
            "cors_origins": settings.cors_origins,
        },
        "notes": notes,
    }


@router.get("/agents")
async def list_agents(status: Optional[Literal["active", "revoked", "suspended"]] = None, q: Optional[str] = Query(None, max_length=40)):
    db = get_db()
    query: dict = {}
    if status:
        query["status"] = status
    if q:
        query["public_id"] = {"$regex": f"^{re.escape(q.strip())}", "$options": "i"}
    docs = await db.agents.find(query).sort("created_at", -1).limit(200).to_list(200)
    owner_ids = list({d["owner_id"] for d in docs if d.get("owner_id")})
    owners = {u["_id"]: u["email"] async for u in db.users.find({"_id": {"$in": owner_ids}}, {"email": 1})}
    return {"items": [{**AgentDoc.from_mongo(d).owner_view(), "owner_email": owners.get(d.get("owner_id"))} for d in docs]}


@router.post("/agents/{public_id}/suspend", dependencies=mutating)
async def suspend_agent(public_id: str, body: SuspendIn):
    db = get_db()
    doc = await db.agents.find_one_and_update(
        {"public_id": public_id, "status": "active"},
        {"$set": {"status": "suspended", "suspended_reason": body.reason.strip() or None, "suspended_at": utcnow()}},
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Active agent not found")
    excluded = await db.measurements.update_many({"agent_id": doc["_id"]}, {"$set": {"excluded": True}})
    return {"ok": True, "excluded_measurements": excluded.modified_count}


@router.post("/agents/{public_id}/reinstate", dependencies=mutating)
async def reinstate_agent(public_id: str):
    db = get_db()
    doc = await db.agents.find_one_and_update(
        {"public_id": public_id, "status": "suspended"},
        {"$set": {"status": "active", "suspended_reason": None}},
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Suspended agent not found")
    restored = await db.measurements.update_many({"agent_id": doc["_id"]}, {"$set": {"excluded": False}})
    return {"ok": True, "restored_measurements": restored.modified_count}


@router.get("/services")
async def list_services():
    docs = await get_db().services.find({}, {"_id": 0, "slug": 1, "name": 1, "active": 1, "retired": 1, "category": 1, "updated_at": 1}).to_list(1000)
    return {"items": [{**d, "updated_at": iso(d.get("updated_at"))} for d in sorted(docs, key=lambda d: d["slug"])]}


@router.post("/services/{slug}/active", dependencies=mutating)
async def toggle_service(slug: str, body: ServiceToggleIn):
    if slug not in get_adapters():
        raise HTTPException(status_code=404, detail="Service not found")
    await get_db().services.update_one({"slug": slug}, {"$set": {"active": body.active}})
    return {"slug": slug, "active": body.active}
