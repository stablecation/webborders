from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from webborders import ingestion
from webborders.adapters.registry import active_slugs, targets_payload
from webborders.config import settings
from webborders.database import get_db
from webborders.deps import current_agent
from webborders.geo import country_name
from webborders.models import AgentDoc, SubmissionIn
from webborders.timeutil import iso, utcnow

router = APIRouter(prefix="/api/v1/agent", tags=["agent"])
MAX_BODY_BYTES = 512 * 1024


@router.get("/tasks")
async def tasks(agent: AgentDoc = Depends(current_agent)):
    await get_db().agents.update_one({"_id": agent.id}, {"$set": {"last_seen_at": utcnow()}})
    return {
        "agent": {"public_id": agent.public_id, "country": agent.country, "country_name": country_name(agent.country),
                  "network_type": agent.network_type, "vantage": agent.vantage, "trust": agent.trust},
        "interval_seconds": settings.agent_interval_seconds,
        "timeout_seconds": settings.agent_timeout_seconds,
        "max_batch": settings.agent_max_batch,
        "targets": targets_payload(await active_slugs()),
        "server_time": iso(utcnow()),
    }


@router.post("/measurements")
async def submit(request: Request, agent: AgentDoc = Depends(current_agent)):
    length = request.headers.get("content-length")
    if length is None or not length.isdigit() or int(length) > MAX_BODY_BYTES:
        raise HTTPException(status_code=413, detail=f"Body must declare Content-Length and be at most {MAX_BODY_BYTES} bytes")
    try:
        submission = SubmissionIn.model_validate_json(await request.body())
    except ValidationError as exc:
        raise RequestValidationError(exc.errors(include_url=False, include_context=False))
    try:
        return await ingestion.ingest(agent, submission)
    except ingestion.SubmissionRateLimited:
        raise HTTPException(status_code=429, detail="Hourly measurement budget exceeded for this agent", headers={"Retry-After": "3600"})
