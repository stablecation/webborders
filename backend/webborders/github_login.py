"""GitHub OAuth for the browser, using a short-lived browser-bound PKCE challenge."""
import base64
import hashlib
import os
import secrets
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse
from pymongo.errors import DuplicateKeyError

from webborders import sessions
from webborders.config import settings
from webborders.database import get_db
from webborders.deps import authenticate, session_token
from webborders.routers.auth import _set_cookies
from webborders.timeutil import utcnow

router = APIRouter(prefix="/api/auth/github", tags=["auth"])
COOKIE = "wb_github_verifier"
PATH = "/api/auth/github"


def challenge(verifier):
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")


def config():
    client = os.getenv("GITHUB_CLIENT_ID")
    secret = os.getenv("GITHUB_CLIENT_SECRET")
    if not client or not secret or not settings.public_base_url:
        raise HTTPException(503, "GitHub sign-in has not been configured.")
    return client, secret, settings.public_base_url + PATH + "/callback"


@router.get("")
async def start(next: str = '/account'):
    try:
        client, _, callback = config()
    except HTTPException:
        return RedirectResponse('/login?error=configuration', 303)
    verifier = secrets.token_urlsafe(48)
    state = secrets.token_urlsafe(32)
    params = dict(client_id=client, redirect_uri=callback, scope="user:email", state=state,
                  code_challenge=challenge(verifier), code_challenge_method="S256")
    response = RedirectResponse("https://github.com/login/oauth/authorize?" + urlencode(params), 303)
    response.set_cookie(COOKIE, state + "." + verifier + "." + ("admin" if next == "/admin" else "account"), max_age=600, path=PATH,
                        httponly=True, secure=settings.cookie_secure, samesite="lax")
    response.headers["Cache-Control"] = "no-store"
    return response


async def identity(code, verifier):
    client_id, secret, callback = config()
    async with httpx.AsyncClient(timeout=10, headers={"Accept": "application/json"}) as client:
        token = await client.post("https://github.com/login/oauth/access_token", data=dict(
            client_id=client_id, client_secret=secret, code=code, redirect_uri=callback, code_verifier=verifier))
        token.raise_for_status()
        access = token.json().get("access_token")
        if not access:
            raise ValueError("Code exchange failed")
        headers = {"Authorization": "Bearer " + access}
        profile = await client.get("https://api.github.com/user", headers=headers)
        profile.raise_for_status()
        emails = await client.get("https://api.github.com/user/emails", headers=headers)
        emails.raise_for_status()
        email = next((x["email"] for x in emails.json() if x.get("primary") and x.get("verified")), None)
        return str(profile.json()["id"]), profile.json()["login"], email


@router.get("/callback")
async def callback(request: Request, code: str = "", state: str = ""):
    expected, _, saved = request.cookies.get(COOKIE, "").partition(".")
    verifier, _, destination = saved.partition(".")
    response = RedirectResponse("/login?error=github", 303)
    response.delete_cookie(COOKIE, path=PATH)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    if not code or not verifier or not secrets.compare_digest(expected.encode(), state.encode()):
        return response
    try:
        github_id, login, email = await identity(code, verifier)
    except (httpx.HTTPError, KeyError, ValueError):
        return response
    if not email:
        response.headers["location"] = "/login?error=email"
        return response
    users = get_db().users
    doc = await users.find_one({"github_id": github_id})
    owner = None
    if session_token(request):
        try:
            owner, _ = await authenticate(session_token(request), "access")
        except HTTPException:
            pass
    if owner and ((doc and doc["_id"] != owner.id) or (not doc and owner.email.lower() != email.lower())):
        response.headers["location"] = "/login?error=link"
        return response
    if not doc:
        email = email.lower()
        legacy = await users.find_one({"email": email})
        if legacy:
            if not owner or owner.id != legacy["_id"] or legacy.get("github_id"):
                response.headers["location"] = "/login?error=link"
                return response
            try:
                result = await users.update_one({"_id": owner.id, "github_id": {"$exists": False}},
                                                {"$set": {"github_id": github_id, "github_login": login}})
            except DuplicateKeyError:
                return response
            if not result.modified_count:
                return response
            doc = legacy
        else:
            doc = {"_id": "github-" + github_id, "email": email, "github_id": github_id, "github_login": login,
                   "role": "contributor", "created_at": utcnow()}
            try:
                await users.insert_one(doc)
            except DuplicateKeyError:
                return response
    await users.update_one({"_id": doc["_id"]}, {"$set": {"github_login": login}})
    _set_cookies(response, await sessions.create(doc["_id"]))
    response.headers["location"] = "/admin" if destination == "admin" else "/account"
    return response
