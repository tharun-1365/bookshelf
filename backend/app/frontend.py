"""Production only: serve the built React app from the API process.

In development the Vite dev server serves the frontend and proxies /api here.
In production there is no Vite: this module makes FastAPI hand out the files
that "npm run build" produced, so one process on one origin serves both the
pages and the API. Same origin means the session cookie works exactly as in
development, with no CORS configuration.
"""

from pathlib import Path

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles


def mount_frontend(app: FastAPI, dist: Path) -> None:
    """Register static file serving. Must be called after all API routers."""
    dist = dist.resolve()
    index = dist / "index.html"
    if not index.is_file():
        raise RuntimeError(f"FRONTEND_DIST has no index.html: {dist}")

    # Vite puts JS/CSS in /assets with a content hash in each file name, so
    # browsers may cache them forever: a new build produces new names.
    app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str) -> FileResponse:
        # Unknown API paths stay JSON 404s instead of returning a web page.
        if path == "api" or path.startswith("api/"):
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="not found")

        # A real file in the build output (favicon.svg). The resolve() +
        # is_relative_to() pair stops "../" from escaping the dist folder.
        candidate = (dist / path).resolve()
        if path and candidate.is_file() and candidate.is_relative_to(dist):
            return FileResponse(candidate)

        # Everything else (/shelf, /u/alice, /login, ...) is a client-side
        # route: send index.html and let React Router render the page.
        # no-cache so a new deployment is picked up on the next visit.
        return FileResponse(index, headers={"Cache-Control": "no-cache"})
