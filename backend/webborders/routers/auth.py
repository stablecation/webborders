import uuid
from datetime import timedelta

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response

from webborders import rate_limit
from webborders.config import settings
from webborders.database import get_db
from webborders.deps import current_user, require_web_client
from webborders.models import LoginIn, RegisterIn, UserDoc
from webborders.security import (
    ACCESS_TTL, REFRESH_TTL, create_token, decode_token, hash_password, request_ip_hash, sha256_hex, verify_password,
)
from webborders.timeutil import utcnow

router = APIRouter(prefix="/api/auth", tags=["auth"])
MAX_FAILED_LOGINS = 5
LOCKOUT = timedelta(minutes=15)


def _set_session(response: Response, user_id: str) -> None:
    common = {"httponly": True, "secure": settings.cookie_secure, "samesite": "lax", "path": "/"}
    response.set_cookie("access_token", create_token(user_id, "access"), max_age=int(ACCESS_TTL.total_seconds()), **common)
    response.set_cookie("refresh_token", create_token(user_id, "refresh"), max_age=int(REFRESH_TTL.total_seconds()), **common)


@router.post("/register", dependencies=[Depends(require_web_client)])
async def register(body: RegisterIn, request: Request, response: Response):
    await rate_limit.enforce(f"register:{request_ip_hash(request)}", settings.registrations_per_ip_per_hour, 3600,
                             message="Too many registrations from this network. Try again later.")
    db = get_db()
    email = body.email.lower()
    if await db.users.find_one({"email": email}):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    doc = {"_id": str(uuid.uuid4()), "email": email, "password_hash": hash_password(body.password),
           "role": "contributor", "created_at": utcnow()}
    await db.users.insert_one(doc)
    _set_session(response, doc["_id"])
    return UserDoc.from_mongo(doc).public()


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
    if not doc or not verify_password(body.password, doc["password_hash"]):
        count = (attempt or {}).get("count", 0) + 1
        update = {"count": count, "expires_at": now + LOCKOUT}
        if count >= MAX_FAILED_LOGINS:
            update["locked_until"] = now + LOCKOUT
        await db.login_attempts.update_one({"_id": identifier}, {"$set": update}, upsert=True)
        raise HTTPException(status_code=401, detail="Invalid email or password")
    await db.login_attempts.delete_one({"_id": identifier})
    _set_session(response, doc["_id"])
    return UserDoc.from_mongo(doc).public()


@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("refresh_token", path="/")
    return {"ok": True}


@router.get("/me")
async def me(user: UserDoc = Depends(current_user)):
    return user.public()


@router.post("/refresh")
async def refresh(request: Request, response: Response):
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = decode_token(token, "refresh")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid session")
    doc = await get_db().users.find_one({"_id": payload["sub"]})
    if not doc:
        raise HTTPException(status_code=401, detail="User not found")
    _set_session(response, doc["_id"])
    return UserDoc.from_mongo(doc).public()
