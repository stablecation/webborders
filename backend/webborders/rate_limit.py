import time
from datetime import datetime, timezone

from fastapi import HTTPException
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from webborders.database import get_db


async def hit(key: str, limit: int, window_seconds: int, amount: int = 1) -> bool:
    """Fixed-window counter shared by all workers. Returns False once the limit is exceeded."""
    window = int(time.time() // window_seconds)
    expires_at = datetime.fromtimestamp((window + 1) * window_seconds, tz=timezone.utc)
    query = {"_id": f"{key}:{window}"}
    update = {"$inc": {"count": amount}, "$setOnInsert": {"expires_at": expires_at}}
    collection = get_db().rate_limits
    try:
        doc = await collection.find_one_and_update(query, update, upsert=True, return_document=ReturnDocument.AFTER)
    except DuplicateKeyError:
        doc = await collection.find_one_and_update(query, update, return_document=ReturnDocument.AFTER)
    return doc["count"] <= limit


def retry_after(window_seconds: int) -> int:
    return int(window_seconds - (time.time() % window_seconds)) + 1


async def enforce(key: str, limit: int, window_seconds: int, amount: int = 1, message: str = "Too many requests") -> None:
    if not await hit(key, limit, window_seconds, amount):
        raise HTTPException(status_code=429, detail=message, headers={"Retry-After": str(retry_after(window_seconds))})
