import jwt
from fastapi import Depends, HTTPException, Request

from webborders.database import get_db
from webborders.models import AgentDoc, UserDoc
from webborders.security import decode_token, keys_match, parse_agent_key


def _session_token(request: Request) -> str | None:
    token = request.cookies.get("access_token")
    if token:
        return token
    header = request.headers.get("authorization", "")
    if header.lower().startswith("bearer ") and not header[7:].startswith("wbk_"):
        return header[7:].strip()
    return None


async def current_user(request: Request) -> UserDoc:
    token = _session_token(request)
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = decode_token(token, "access")
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Session expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid session")
    doc = await get_db().users.find_one({"_id": payload["sub"]})
    if not doc:
        raise HTTPException(status_code=401, detail="User not found")
    return UserDoc.from_mongo(doc)


async def require_admin(user: UserDoc = Depends(current_user)) -> UserDoc:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Administrator access required")
    return user


def require_web_client(request: Request) -> None:
    """CSRF defence in depth: cross-site forms cannot set custom headers."""
    if request.headers.get("x-webborders-client") != "web":
        raise HTTPException(status_code=403, detail="Missing X-WebBorders-Client header")


async def current_agent(request: Request) -> AgentDoc:
    header = request.headers.get("authorization", "")
    key = header[7:].strip() if header.lower().startswith("bearer ") else ""
    prefix = parse_agent_key(key)
    if not prefix:
        raise HTTPException(status_code=401, detail="Missing or malformed agent key", headers={"WWW-Authenticate": "Bearer"})
    doc = await get_db().agents.find_one({"key_prefix": prefix})
    if not doc or not keys_match(key, doc.get("key_hash")):
        raise HTTPException(status_code=401, detail="Invalid agent key", headers={"WWW-Authenticate": "Bearer"})
    agent = AgentDoc.from_mongo(doc)
    if agent.status == "revoked":
        raise HTTPException(status_code=401, detail="This agent key has been revoked")
    if agent.status == "suspended":
        raise HTTPException(status_code=403, detail="This agent has been suspended by moderators")
    return agent
