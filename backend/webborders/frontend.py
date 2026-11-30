"""Serve the compiled React app in the optional single-container deployment."""
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse

# Keep in sync with frontend/nginx-security-headers.conf. The existing middleware
# supplies the remaining security headers without overriding this page policy.
PAGE_CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com data:; img-src 'self' data: blob:; connect-src 'self'; "
    "worker-src 'self' blob:; child-src 'self' blob:; manifest-src 'self'; object-src 'none'; "
    "base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
)


def mount_frontend(app: FastAPI, build_dir: Path) -> None:
    """Mount only the build directory, after registering every API route."""
    root = build_dir.resolve()
    index = root / "index.html"
    if not index.is_file():
        raise RuntimeError(f"Frontend build is missing index.html: {root}")

    @app.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    async def frontend(request: Request, path: str):
        # Missing API endpoints must remain JSON 404s, not HTML with status 200.
        if path == "api" or path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")
        # Do not expose files outside the build root (including symlink escapes).
        if any(part.startswith(".") or "\\" in part for part in path.split("/") if part):
            raise HTTPException(status_code=404, detail="Not Found")
        target = (root / path).resolve()
        if not target.is_relative_to(root):
            raise HTTPException(status_code=404, detail="Not Found")
        if not target.is_file():
            # React handles client-side routes. Missing assets should still be 404.
            if path.startswith(("static/", "geo/")) or Path(path).suffix or (
                path and "text/html" not in request.headers.get("accept", "")
            ):
                raise HTTPException(status_code=404, detail="Not Found")
            target = index
        headers = {
            "Content-Security-Policy": PAGE_CSP,
            "Cache-Control": "public, max-age=31536000, immutable" if path.startswith("static/") else "no-cache",
        }
        return FileResponse(target, headers=headers)
