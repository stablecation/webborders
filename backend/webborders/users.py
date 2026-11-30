import logging
import uuid

from webborders.config import settings
from webborders.database import get_db
from webborders.security import hash_password
from webborders.timeutil import utcnow

logger = logging.getLogger(__name__)


async def seed_admin() -> None:
    """Create the admin once. Never overwrite an existing account (its password may have been changed)."""
    if not settings.admin_email or not settings.admin_password:
        logger.info("ADMIN_EMAIL/ADMIN_PASSWORD not set; skipping admin seeding")
        return
    db = get_db()
    if await db.users.find_one({"email": settings.admin_email}):
        return
    await db.users.insert_one({
        "_id": str(uuid.uuid4()),
        "email": settings.admin_email,
        "password_hash": hash_password(settings.admin_password),
        "role": "admin",
        "created_at": utcnow(),
    })
    logger.info("Seeded admin account %s", settings.admin_email)
