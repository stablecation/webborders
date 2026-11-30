import asyncio
import uuid

from fastapi import APIRouter, Depends, HTTPException

from webborders import alerts, rate_limit
from webborders.adapters.registry import get_adapters
from webborders.config import settings
from webborders.database import get_db
from webborders.deps import current_user, require_web_client
from webborders.models import AgentCreate, AgentDoc, UserDoc, WebhookCreate, WebhookDoc
from webborders.net_safety import UnsafeURL, check_public_url, resolve_public
from webborders.security import new_agent_key, new_public_id, new_webhook_secret
from webborders.timeutil import iso, utcnow

router = APIRouter(prefix="/api/v1/me", tags=["account"])
mutating = [Depends(require_web_client)]


@router.get("/agents")
async def my_agents(user: UserDoc = Depends(current_user)):
    docs = await get_db().agents.find({"owner_id": user.id}).sort("created_at", -1).to_list(100)
    return {"items": [AgentDoc.from_mongo(d).owner_view() for d in docs], "max_active": settings.max_agents_per_user}


@router.post("/agents", dependencies=mutating, status_code=201)
async def create_agent(body: AgentCreate, user: UserDoc = Depends(current_user)):
    db = get_db()
    active = await db.agents.count_documents({"owner_id": user.id, "status": {"$ne": "revoked"}})
    if active >= settings.max_agents_per_user:
        raise HTTPException(status_code=409, detail=f"You can have at most {settings.max_agents_per_user} active agents. Revoke one first.")
    await rate_limit.enforce(f"agent-create:{user.id}", 10, 86400, message="Agent creation limit reached for today")
    key, prefix, key_hash = new_agent_key()
    doc = {
        "_id": str(uuid.uuid4()), "public_id": new_public_id("ag"), "owner_id": user.id, "kind": "volunteer",
        "label": body.label, "country": body.country, "network_type": body.network_type,
        "vantage": "datacenter" if body.network_type == "datacenter" else "community", "asn": body.asn,
        "key_prefix": prefix, "key_hash": key_hash, "status": "active", "trust": "probation",
        "created_at": utcnow(), "last_seen_at": None, "accepted_count": 0, "rejected_count": 0,
        "location_source": "self_declared",
    }
    await db.agents.insert_one(doc)
    active_ids = [a["_id"] async for a in db.agents.find({"owner_id": user.id, "status": {"$ne": "revoked"}}, {"_id": 1}).sort([("created_at", 1), ("_id", 1)])]
    if doc["_id"] not in active_ids[:settings.max_agents_per_user]:
        await db.agents.update_one({"_id": doc["_id"]}, {"$set": {"status": "revoked", "revoked_at": utcnow()}})
        raise HTTPException(status_code=409, detail=f"You can have at most {settings.max_agents_per_user} active agents. Revoke one first.")
    return {"agent": AgentDoc.from_mongo(doc).owner_view(), "key": key,
            "notice": "Copy this key now. It is stored only as a hash and cannot be shown again."}


@router.post("/agents/{public_id}/revoke", dependencies=mutating)
async def revoke_agent(public_id: str, user: UserDoc = Depends(current_user)):
    result = await get_db().agents.update_one(
        {"public_id": public_id, "owner_id": user.id, "status": {"$ne": "revoked"}},
        {"$set": {"status": "revoked", "revoked_at": utcnow(), "key_hash": None}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Agent not found or already revoked")
    return {"ok": True}


@router.get("/webhooks")
async def my_webhooks(user: UserDoc = Depends(current_user)):
    docs = await get_db().webhooks.find({"user_id": user.id}).sort("created_at", -1).to_list(50)
    return {"items": [WebhookDoc.from_mongo(d).owner_view() for d in docs], "max": settings.max_webhooks_per_user}


@router.post("/webhooks", dependencies=mutating, status_code=201)
async def create_webhook(body: WebhookCreate, user: UserDoc = Depends(current_user)):
    db = get_db()
    unknown = [s for s in body.service_slugs if s not in get_adapters()]
    if unknown:
        raise HTTPException(status_code=400, detail=f"Unknown services: {', '.join(unknown)}")
    try:
        _, host, port, _ = check_public_url(body.url, settings.allow_http_webhooks)
        await asyncio.to_thread(resolve_public, host, port)
    except UnsafeURL as exc:
        raise HTTPException(status_code=400, detail=f"Webhook URL rejected: {exc}")
    if await db.webhooks.count_documents({"user_id": user.id}) >= settings.max_webhooks_per_user:
        raise HTTPException(status_code=409, detail=f"You can have at most {settings.max_webhooks_per_user} webhooks")
    secret = new_webhook_secret()
    doc = {
        "_id": str(uuid.uuid4()), "user_id": user.id, "url": body.url.strip(), "description": body.description.strip(),
        "service_slugs": sorted(set(body.service_slugs)), "countries": body.countries, "vantages": sorted(set(body.vantages)),
        "secret": secret, "active": True, "created_at": utcnow(), "failure_count": 0,
        "last_delivery_at": None, "last_status": None,
    }
    await db.webhooks.insert_one(doc)
    return {"webhook": WebhookDoc.from_mongo(doc).owner_view(), "secret": secret,
            "notice": "Use this secret to verify the X-WebBorders-Signature header. It is shown only once."}


async def _own_webhook(webhook_id: str, user: UserDoc) -> dict:
    doc = await get_db().webhooks.find_one({"_id": webhook_id, "user_id": user.id})
    if not doc:
        raise HTTPException(status_code=404, detail="Webhook not found")
    return doc


@router.delete("/webhooks/{webhook_id}", dependencies=mutating)
async def delete_webhook(webhook_id: str, user: UserDoc = Depends(current_user)):
    await _own_webhook(webhook_id, user)
    await get_db().webhooks.delete_one({"_id": webhook_id})
    await get_db().webhook_deliveries.delete_many({"webhook_id": webhook_id})
    return {"ok": True}


@router.post("/webhooks/{webhook_id}/test", dependencies=mutating)
async def test_webhook(webhook_id: str, user: UserDoc = Depends(current_user)):
    hook = await _own_webhook(webhook_id, user)
    await rate_limit.enforce(f"webhook-test:{user.id}", 5, 60, message="Too many test deliveries; wait a minute")
    payload = {"test": True, "message": "Test delivery from WebBorders. This is not an availability observation.", "sent_at": iso(utcnow())}
    return await alerts.deliver(hook, "webhook.test", payload)


@router.get("/webhooks/{webhook_id}/deliveries")
async def webhook_deliveries(webhook_id: str, user: UserDoc = Depends(current_user)):
    await _own_webhook(webhook_id, user)
    docs = await get_db().webhook_deliveries.find({"webhook_id": webhook_id}).sort("attempted_at", -1).limit(25).to_list(25)
    return {"items": [{"id": d["_id"], "event_type": d["event_type"], "ok": d["ok"], "status_code": d.get("status_code"),
                       "error": d.get("error"), "attempted_at": iso(d["attempted_at"])} for d in docs]}
