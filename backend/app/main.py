"""Application entry point.

Run from the backend folder:
    uvicorn app.main:app --reload

Every route is mounted under /api so the frontend dev server can later
forward "/api/*" to this process and serve everything else itself.
"""

from fastapi import FastAPI

from app.routers import auth, books, health, users

app = FastAPI(title="Bookshelf API", version="0.1.0")

app.include_router(health.router, prefix="/api")
app.include_router(auth.router, prefix="/api")
app.include_router(books.router, prefix="/api")
app.include_router(users.router, prefix="/api")
