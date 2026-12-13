"""Application entry point.

Run from the backend folder:
    uvicorn app.main:app --reload

Every API route is mounted under /api. In development the Vite dev server
forwards "/api/*" here; in production this process also serves the built
frontend (see app/frontend.py).
"""

from pathlib import Path

from fastapi import FastAPI

from app.config import get_settings
from app.frontend import mount_frontend
from app.routers import auth, books, health, users


def create_app(frontend_dist: Path | None = None) -> FastAPI:
    app = FastAPI(title="Bookshelf API", version="0.1.0")

    app.include_router(health.router, prefix="/api")
    app.include_router(auth.router, prefix="/api")
    app.include_router(books.router, prefix="/api")
    app.include_router(users.router, prefix="/api")

    # Last, because it registers a catch-all route for the web pages.
    if frontend_dist is not None:
        mount_frontend(app, frontend_dist)

    return app


app = create_app(get_settings().frontend_dist)
