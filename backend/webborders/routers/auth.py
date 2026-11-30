import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pymongo.errors import DuplicateKeyError

from webborders import rate_limit, sessions
from webborders.config import settings
from webborders.database import get_db
from webborders.deps import authenticate, current_user, require_web_client, session_token
from webborders.models import LoginIn, RegisterIn, SessionDoc, UserDoc
from webborders.security import (
    ACCESS_TTL, DUMMY_PASSWORD_HASH, create_token, hash_password, request_ip_hash, session_id_of, sha256_hex, verify_password,
)
from webborders.timeutil import utcnow

router = APIRouter(prefix="/api/auth", tags=["auth"])
MAX_FAILED_LOGINS = 5
LOCKOUT = timedelta(minutes=15)
REGISTRATION_RECEIVED = {"ok": True, "detail": "If this email address can be registered, the account is now ready. Sign in to continue."}


def _set_cookies(response: Response, session: SessionDoc) -> None:
    common = {"httponly": True, "secure": settings.cookie_secure, "samesite": "lax", "path": "/"}
    lifetime = max(0, int((session.expires_at - utcnow()).total_seconds()))
    response.set_cookie("access_token", create_token(session, "access"), max_age=min(lifetime, int(ACCESS_TTL.total_seconds())), **common)
    response.set_cookie("refresh_token", create_token(session, "refresh"), max_age=lifetime, **common)


@router.post("/register", status_code=202, dependencies=[Depends(require_web_client)])
async def register(body: RegisterIn, request: Request):
    """Answers identically whether or not the address is already registered, and never signs in."""
    await rate_limit.enforce(f"register:{request_ip_hash(request)}", settings.registrations_per_ip_per_hour, 3600,
                             message="Too many registrations from this network. Try again later.")
    doc = {"_id": str(uuid.uuid4()), "email": body.email.lower(), "password_hash": hash_password(body.password),
           "role": "contributor", "created_at": utcnow()}
    try:
        await get_db().users.insert_one(doc)
    except DuplicateKeyError:
        pass
    return REGISTRATION_RECEIVED


@router.post("/login", dependencies=[Depends(require_web_client)])
async def login(body: LoginIn, request: Request, response: Response):
    db = get_db()
    email = body.email.lower()
    identifier = sha256_hex(f"{request_ip_hash(request)}:{email}")
    now = utcnow()
    attempt = await db.login_attempts.find_one({"_id": identifier})
    if attempt and attempt.get("locked_until") and attempt["locked_until"] > now:
        raise HTTPException(status_code=429, detail="Too many failed attempts. Try again in 15 minutes.")
    doc = await db.users.find_one({"email": email})
    password_ok = verify_password(body.password, doc["password_hash"] if doc else DUMMY_PASSWORD_HASH)
    if not doc or not password_ok:
        count = (attempt or {}).get("count", 0) + 1
        update = {"count": count, "expires_at": now + LOCKOUT}
        if count >= MAX_FAILED_LOGINS:
            update["locked_until"] = now + LOCKOUT
        await db.login_attempts.update_one({"_id": identifier}, {"$set": update}, upsert=True)
        raise HTTPException(status_code=401, detail="Invalid email or password")
    await db.login_attempts.update_one({"_id": identifier}, {"$set": {"count": 0, "locked_until": None}})
    _set_cookies(response, await sessions.create(doc["_id"]))
    return UserDoc.from_mongo(doc).public()


@router.post("/logout", dependencies=[Depends(require_web_client)])
async def logout(request: Request, response: Response):
    """Revokes the session on the server, so every copy of its tokens stops working at once."""
    for token, kind in ((session_token(request), "access"), (request.cookies.get("refresh_token"), "refresh")):
        session_id = session_id_of(token, kind)
        if session_id:
            await sessions.revoke(session_id)
    for name in ("access_token", "refresh_token"):
        response.delete_cookie(name, path="/", secure=settings.cookie_secure, httponly=True, samesite="lax")
    return {"ok": True}


@router.get("/me")
async def me(user: UserDoc = Depends(current_user)):
    return user.public()


@router.post("/refresh", dependencies=[Depends(require_web_client)])
async def refresh(request: Request, response: Response):
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    user, session = await authenticate(token, "refresh")
    _set_cookies(response, await sessions.extend(session))
    return user.public()
