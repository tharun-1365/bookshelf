# Bookshelf

A website where a user records the books they have finished (rating, notes,
finish date) and shares a public, read-only shelf page.

## Stack

| Layer    | Technology                                   |
|----------|----------------------------------------------|
| Frontend | React + TypeScript, built with Vite (step 7) |
| Backend  | FastAPI (Python), SQLAlchemy 2               |
| Database | PostgreSQL 16 (Docker container in dev)      |

## Layout

```
bookshelf/
├── docker-compose.yml     PostgreSQL container for local development
├── .env.example           template for .env (copy it, do not commit .env)
└── backend/
    ├── requirements.txt   pinned Python dependencies
    ├── alembic.ini        Alembic configuration
    ├── alembic/
    │   ├── env.py         connects Alembic to the app's engine + models
    │   └── versions/      migration scripts, applied in order
    ├── app/
    │   ├── main.py        FastAPI app, mounts routers under /api
    │   ├── config.py      settings loaded from .env
    │   ├── db.py          engine, Base, per-request session
    │   ├── models/        ORM models: User, ShelfEntry
    │   └── routers/
    │       └── health.py  GET /api/health
    └── tests/
        ├── conftest.py    fixtures: rolled-back DB session, HTTP client
        ├── test_health.py
        └── test_schema.py
```

## Prerequisites

- Python 3.11+
- Docker Desktop (running)
- Git

## First-time setup (Windows PowerShell)

```powershell
cd D:\bookshelf

# 1. Environment file
copy .env.example .env

# 2. Start PostgreSQL (downloads the image on first run)
docker compose up -d
docker compose ps          # STATUS should show "healthy"

# 3. Python virtual environment + dependencies
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 4. Create the tables
alembic upgrade head
```

If `Activate.ps1` is blocked by the execution policy, run once:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

## Run the backend

```powershell
cd D:\bookshelf\backend
.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

- Health check: http://localhost:8000/api/health
- Interactive API docs (Swagger UI): http://localhost:8000/docs

## Run the tests

```powershell
cd D:\bookshelf\backend
.venv\Scripts\Activate.ps1
pytest
```

The tests talk to the real PostgreSQL container, so it must be running and
migrated. Each test runs inside a transaction that is rolled back, so no test
data is left in the database.

## Migrations (run from backend/, venv active)

```powershell
alembic upgrade head                            # apply all pending migrations
alembic current                                 # show the applied revision
alembic revision --autogenerate -m "message"    # after changing a model
alembic downgrade -1                            # undo the last migration
```

Schema changes always go through a migration script; tables are never
created or altered by hand.

## Database commands

```powershell
docker compose stop        # stop the database, keep the data
docker compose up -d       # start it again
docker compose down -v     # delete the database and all its data
docker exec -it bookshelf-db psql -U bookshelf -d bookshelf   # SQL prompt
```

## Build status

- [x] Step 1 - project skeleton + database container
- [x] Step 2 - backend skeleton + health endpoint
- [x] Step 3 - schema + migrations (Alembic)
- [ ] Step 4 - authentication
- [ ] Step 5 - shelf CRUD
- [ ] Step 6 - public shelf endpoint
- [ ] Step 7 - frontend skeleton
- [ ] Step 8 - frontend shelf pages
- [ ] Step 9 - hardening
- [ ] Step 10 - deployment
