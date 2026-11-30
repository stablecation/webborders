"""Server-side sessions. A token is honoured only while its session exists, is unexpired and is not revoked."""
import secrets
from datetime import datetime, timedelta
from typing import Optional

from webborders.database import get_db
from webborders.models import SessionDoc
from webborders.timeutil import utcnow

SESSION_IDLE_TTL = timedelta(days=7)
SESSION_MAX_AGE = timedelta(days=30)


def expiry(created_at: datetime, now: datetime) -> datetime:
    """Sliding idle timeout, capped by an absolute lifetime."""
    return min(now + SESSION_IDLE_TTL, created_at + SESSION_MAX_AGE)


async def create(user_id: str) -> SessionDoc:
    now = utcnow()
    session = SessionDoc(id=secrets.token_urlsafe(24), user_id=user_id, created_at=now, expires_at=expiry(now, now))
    await get_db().sessions.insert_one(session.to_mongo())
    return session


async def get_active(session_id: str, user_id: str) -> Optional[SessionDoc]:
    query = {"_id": session_id, "user_id": user_id, "revoked_at": None, "expires_at": {"$gt": utcnow()}}
    doc = await get_db().sessions.find_one(query)
    return SessionDoc.from_mongo(doc) if doc else None


async def extend(session: SessionDoc) -> SessionDoc:
    expires_at = expiry(session.created_at, utcnow())
    await get_db().sessions.update_one({"_id": session.id, "revoked_at": None}, {"$set": {"expires_at": expires_at}})
    return session.model_copy(update={"expires_at": expires_at})


async def revoke(session_id: str) -> None:
    await get_db().sessions.update_one({"_id": session_id, "revoked_at": None}, {"$set": {"revoked_at": utcnow()}})
