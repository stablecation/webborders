from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

import asyncio  # noqa: E402
import logging  # noqa: E402
import os  # noqa: E402
from contextlib import asynccontextmanager, suppress  # noqa: E402

from fastapi import FastAPI, Request  # noqa: E402
from fastapi.responses import JSONResponse  # noqa: E402
from starlette.middleware.cors import CORSMiddleware  # noqa: E402

from webborders import __version__, database, rate_limit, reference_agent  # noqa: E402
from webborders.adapters.registry import sync_services  # noqa: E402
from webborders.config import settings  # noqa: E402
from webborders.http_security import MAX_REQUEST_BYTES, BodySizeLimitMiddleware, SecurityHeadersMiddleware  # noqa: E402
from webborders.routers import account, admin, agent_api, auth, exports, insights, services  # noqa: E402
from webborders.security import request_ip_hash  # noqa: E402
from webborders.frontend import mount_frontend  # noqa: E402
from webborders.users import seed_admin  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("webborders")


@asynccontextmanager
async def lifespan(app: FastAPI):
    for note in settings.deployment_notes():
        logger.warning("Deployment check: %s", note)
    await database.connect()
    await sync_services()
    await seed_admin()
    task = reference_agent.start() if settings.reference_agent_enabled else None
    yield
    if task:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
    await database.close()


app = FastAPI(
    title="WebBorders API",
    version=__version__,
    description="Open, community-powered internet availability measurements. Observations, not explanations.",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)
# Added first so it runs innermost: its 413 must reach the route directly, not through the guard's task group.
app.add_middleware(BodySizeLimitMiddleware)


@app.middleware("http")
async def guard(request: Request, call_next):
    path = request.url.path
    length = request.headers.get("content-length")
    if length and length.isdigit() and int(length) > MAX_REQUEST_BYTES:
        return JSONResponse({"detail": "Request body too large"}, status_code=413)
    if request.method == "GET" and path.startswith("/api/v1/") and not path.startswith(("/api/v1/agent/", "/api/v1/health")):
        if not await rate_limit.hit(f"public:{request_ip_hash(request)}", settings.public_rate_limit_per_minute, 60):
            return JSONResponse({"detail": "Rate limit exceeded"}, status_code=429, headers={"Retry-After": str(rate_limit.retry_after(60))})
    response = await call_next(request)
    if path.startswith(("/api/auth", "/api/v1/me", "/api/v1/admin")):
        response.headers["Cache-Control"] = "no-store"
    return response


from webborders import github_login  # noqa: E402

for module in (github_login, auth, services, insights, exports, agent_api, account, admin):
    app.include_router(module.router)

_origins = settings.cors_origins or []
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials="*" not in _origins,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-WebBorders-Client"],
)
app.add_middleware(SecurityHeadersMiddleware)

# Optional same-origin frontend. Register after all API and OpenAPI routes.
if frontend_dir := os.environ.get("WEBBORDERS_FRONTEND_DIR"):
    mount_frontend(app, Path(frontend_dir))
