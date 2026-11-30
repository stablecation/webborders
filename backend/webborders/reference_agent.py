"""Optional built-in agent that measures from the server's own network (a datacenter vantage point).

It uses the exact same probe code as volunteer agents and the same ingestion pipeline.
Its results are always labelled vantage="datacenter" and never represent countrywide availability.
"""
import asyncio
import logging
import os
import sys
import uuid
from datetime import timedelta

from pymongo.errors import DuplicateKeyError

from webborders import ingestion
from webborders.adapters.registry import active_slugs, targets_payload
from webborders.config import REPO_ROOT, settings
from webborders.database import get_db
from webborders.geo import is_country
from webborders.models import AgentDoc, SubmissionIn
from webborders.security import new_public_id
from webborders.timeutil import iso, utcnow

_AGENT_DIR = REPO_ROOT / "agent"
if _AGENT_DIR.is_dir() and str(_AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(_AGENT_DIR))

from webborders_agent import __version__ as AGENT_VERSION  # noqa: E402
from webborders_agent.location import detect_location  # noqa: E402
from webborders_agent.runner import run_all  # noqa: E402

logger = logging.getLogger(__name__)
LOCK_NAME = "reference-agent"
HOLDER = f"{os.getpid()}-{uuid.uuid4().hex[:8]}"
STATE = {"enabled": False, "agent": None, "country": None, "location_source": None, "last_run_at": None,
         "last_accepted": None, "last_rejected": None, "last_error": None, "interval_seconds": None}


def status() -> dict:
    return {**STATE, "last_run_at": iso(STATE["last_run_at"])}


def _resolve_country() -> tuple[str | None, str]:
    configured = settings.reference_agent_country.upper()
    if configured and configured != "AUTO":
        return configured, "operator"
    location = detect_location()
    return (location or {}).get("country"), "cloudflare_trace"


async def ensure_agent() -> AgentDoc | None:
    db = get_db()
    doc = await db.agents.find_one({"kind": "reference", "status": {"$ne": "revoked"}})
    if doc:
        return AgentDoc.from_mongo(doc)
    country, source = await asyncio.to_thread(_resolve_country)
    if not country or not is_country(country):
        STATE["last_error"] = "Could not determine the reference agent's country; set REFERENCE_AGENT_COUNTRY."
        logger.warning(STATE["last_error"])
        return None
    doc = {
        "_id": str(uuid.uuid4()), "public_id": new_public_id("ref"), "owner_id": None, "kind": "reference",
        "label": settings.reference_agent_label, "country": country, "network_type": "datacenter",
        "vantage": "datacenter", "asn": None, "key_prefix": None, "key_hash": None, "status": "active",
        "trust": "reference", "created_at": utcnow(), "last_seen_at": None, "accepted_count": 0,
        "rejected_count": 0, "location_source": source,
    }
    await db.agents.insert_one(doc)
    return AgentDoc.from_mongo(doc)


async def acquire_lock(ttl_seconds: int) -> bool:
    now = utcnow()
    try:
        await get_db().locks.update_one(
            {"_id": LOCK_NAME, "$or": [{"expires_at": {"$lt": now}}, {"holder": HOLDER}]},
            {"$set": {"holder": HOLDER, "expires_at": now + timedelta(seconds=ttl_seconds)}},
            upsert=True,
        )
        return True
    except DuplicateKeyError:
        return False


async def run_once() -> dict | None:
    agent = await ensure_agent()
    if agent is None:
        return None
    STATE.update(agent=agent.public_id, country=agent.country, location_source=agent.location_source)
    if agent.status != "active":
        STATE["last_error"] = "Reference agent is suspended by an administrator."
        return None
    targets = targets_payload(await active_slugs())
    if not targets:
        return None
    measurements = await asyncio.to_thread(run_all, targets, settings.agent_timeout_seconds, 3)
    if not measurements:
        return None
    submission = SubmissionIn.model_validate({"agent_version": AGENT_VERSION, "measurements": measurements})
    result = await ingestion.ingest(agent, submission)
    STATE.update(last_run_at=utcnow(), last_accepted=result["accepted"], last_rejected=len(result["rejected"]), last_error=None)
    if result["rejected"]:
        logger.info("reference agent rejections: %s", result["rejected"][:5])
    return result


async def loop() -> None:
    STATE.update(enabled=True, interval_seconds=settings.reference_agent_interval)
    await asyncio.sleep(10)
    while True:
        try:
            if await acquire_lock(settings.reference_agent_interval - 30):
                await run_once()
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            STATE["last_error"] = type(exc).__name__
            logger.exception("reference agent run failed")
        await asyncio.sleep(settings.reference_agent_interval)


def start() -> asyncio.Task:
    return asyncio.create_task(loop())
