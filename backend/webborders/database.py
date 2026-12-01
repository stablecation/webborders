import logging

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING, IndexModel

from webborders.config import settings
from webborders.timeutil import utcnow

logger = logging.getLogger(__name__)


class _State:
    client = None
    db = None


state = _State()

INDEXES: dict[str, list[IndexModel]] = {
    "users": [IndexModel([("email", ASCENDING)], name="email_unique", unique=True),
              IndexModel([("github_id", ASCENDING)], unique=True, sparse=True)],
    "sessions": [
        IndexModel([("expires_at", ASCENDING)], name="ttl", expireAfterSeconds=0),
        IndexModel([("user_id", ASCENDING)], name="user"),
    ],
    "login_attempts": [IndexModel([("expires_at", ASCENDING)], name="ttl", expireAfterSeconds=0)],
    "rate_limits": [IndexModel([("expires_at", ASCENDING)], name="ttl", expireAfterSeconds=0)],
    "agents": [
        IndexModel([("public_id", ASCENDING)], name="public_id_unique", unique=True),
        IndexModel(
            [("key_prefix", ASCENDING)],
            name="key_prefix_unique",
            unique=True,
            partialFilterExpression={"key_prefix": {"$type": "string"}},
        ),
        IndexModel([("owner_id", ASCENDING)], name="owner"),
        IndexModel([("status", ASCENDING), ("last_seen_at", DESCENDING)], name="status_last_seen"),
        IndexModel([("kind", ASCENDING)], name="kind"),
    ],
    "services": [IndexModel([("slug", ASCENDING)], name="slug_unique", unique=True)],
    "measurements": [
        IndexModel(
            [("agent_id", ASCENDING), ("client_measurement_id", ASCENDING)],
            name="agent_client_id_unique",
            unique=True,
        ),
        IndexModel(
            [("service_slug", ASCENDING), ("vantage", ASCENDING), ("started_at", DESCENDING)],
            name="service_vantage_time",
        ),
        IndexModel(
            [("country", ASCENDING), ("vantage", ASCENDING), ("started_at", DESCENDING)],
            name="country_vantage_time",
        ),
        IndexModel([("started_at", DESCENDING)], name="time"),
        IndexModel(
            [("agent_id", ASCENDING), ("target_id", ASCENDING), ("started_at", DESCENDING)],
            name="agent_target_time",
        ),
    ],
    "status_snapshots": [
        IndexModel(
            [("service_slug", ASCENDING), ("country", ASCENDING), ("vantage", ASCENDING)],
            name="key_unique",
            unique=True,
        )
    ],
    "alert_events": [
        IndexModel([("observed_at", DESCENDING)], name="time"),
        IndexModel([("service_slug", ASCENDING), ("observed_at", DESCENDING)], name="service_time"),
    ],
    "webhooks": [IndexModel([("user_id", ASCENDING)], name="user")],
    "webhook_deliveries": [
        IndexModel([("webhook_id", ASCENDING), ("attempted_at", DESCENDING)], name="hook_time"),
        IndexModel([("attempted_at", ASCENDING)], name="ttl", expireAfterSeconds=30 * 86400),
    ],
}


def get_db() -> AsyncIOMotorDatabase:
    if state.db is None:
        raise RuntimeError("Database is not connected")
    return state.db


async def ensure_indexes() -> None:
    for collection, models in INDEXES.items():
        for model in models:
            try:
                await state.db[collection].create_indexes([model])
            except Exception as exc:  # never block boot on one bad index
                logger.error("ensure_indexes(%s.%s): %s", collection, model.document["name"], exc)


async def strip_measurement_asn() -> int:
    """Earlier versions copied the agent's ASN into each measurement. It belongs on the agent record only."""
    result = await state.db.measurements.update_many({"asn": {"$exists": True}}, {"$unset": {"asn": ""}})
    return result.modified_count


async def migrate() -> None:
    """One-off data fixes for records written by earlier versions. Each runs once per database."""
    marker = {"_id": "measurements-without-asn"}
    try:
        if await state.db.migrations.find_one(marker) is None:
            modified = await strip_measurement_asn()
            await state.db.migrations.update_one(marker, {"$set": {"applied_at": utcnow(), "modified": modified}}, upsert=True)
            logger.info("Removed the legacy asn field from %d measurement records", modified)
    except Exception as exc:  # retried on the next start
        logger.error("migrate(%s): %s", marker["_id"], exc)


async def connect() -> None:
    state.client = AsyncIOMotorClient(settings.mongo_url, tz_aware=True)
    state.db = state.client[settings.db_name]
    await ensure_indexes()
    await migrate()


async def close() -> None:
    if state.client is not None:
        state.client.close()
    state.client = None
    state.db = None
