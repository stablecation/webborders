from fastapi import APIRouter, Depends, HTTPException, Request, Response

from webborders import sessions
from webborders.config import settings
from webborders.deps import authenticate, current_user, require_web_client, session_token
from webborders.models import SessionDoc, UserDoc
from webborders.security import ACCESS_TTL, create_token, session_id_of
from webborders.timeutil import utcnow

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _set_cookies(response: Response, session: SessionDoc) -> None:
    common = {"httponly": True, "secure": settings.cookie_secure, "samesite": "lax", "path": "/"}
    lifetime = max(0, int((session.expires_at - utcnow()).total_seconds()))
    response.set_cookie("access_token", create_token(session, "access"), max_age=min(lifetime, int(ACCESS_TTL.total_seconds())), **common)
    response.set_cookie("refresh_token", create_token(session, "refresh"), max_age=lifetime, **common)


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
