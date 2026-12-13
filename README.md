# Bookshelf

Live: https://bookshelf-zngu.onrender.com (free plan: the first visit after
15 idle minutes takes about a minute to wake)

A website where a user records the books they are reading or have finished
(rating, notes, finish date) and shares a public, read-only shelf page.

## Stack

| Layer    | Technology                                   |
|----------|----------------------------------------------|
| Frontend | React 19 + TypeScript, built with Vite 8     |
| Backend  | FastAPI (Python), SQLAlchemy 2               |
| Database | PostgreSQL 16 (Docker container in dev)      |

## Layout

```
bookshelf/
├── docker-compose.yml     PostgreSQL container for local development
├── .env.example           template for .env (copy it, do not commit .env)
├── frontend/              React app (see "Frontend" below)
└── backend/
    ├── requirements.txt   pinned Python dependencies
    ├── alembic.ini        Alembic configuration
    ├── alembic/
    │   ├── env.py         connects Alembic to the app's engine + models
    │   └── versions/      migration scripts, applied in order
    │                      0001 tables, 0002 reading status
    ├── app/
    │   ├── main.py        FastAPI app, mounts routers under /api
    │   ├── config.py      settings loaded from .env
    │   ├── db.py          engine, Base, per-request session
    │   ├── security.py    password hashing (argon2id), JWT create/verify
    │   ├── deps.py        get_current_user dependency (protects endpoints)
    │   ├── shelf.py       shelf query shared by private and public endpoints
    │   ├── models/        ORM models: User, ShelfEntry
    │   ├── schemas/       request/response shapes (pydantic)
    │   └── routers/
    │       ├── health.py  GET /api/health
    │       ├── auth.py    register, login, logout, me
    │       ├── books.py   the logged-in user's shelf (CRUD)
    │       └── users.py   public read-only shelf
    └── tests/
        ├── conftest.py    fixtures: rolled-back DB session, HTTP client
        ├── test_health.py
        ├── test_schema.py
        ├── test_auth.py
        ├── test_books.py
        └── test_public_shelf.py
```

## Prerequisites

- Node.js 22+ (frontend)
- Python 3.11+
- Docker Desktop (running)
- Git

## First-time setup (Windows PowerShell)

```powershell
cd D:\bookshelf

# 1. Environment file
copy .env.example .env
#    Then generate a signing secret and paste it into .env as JWT_SECRET=<value>
python -c "import secrets; print(secrets.token_urlsafe(48))"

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

## Frontend

```
frontend/
├── index.html             single HTML page; React mounts into #root
├── vite.config.ts         dev server + proxy: /api -> http://127.0.0.1:8000
├── package.json           dependencies and scripts
└── src/
    ├── main.tsx           entry: mounts <App />
    ├── App.tsx            route table
    ├── styles/
    │   ├── theme.css      design tokens: all colours, fonts, radii
    │   └── global.css     base styles, buttons, form fields
    ├── api/               the only code that calls the backend
    │   ├── client.ts      fetch wrapper, ApiError
    │   ├── auth.ts        login, register, logout, current user, visibility
    │   ├── books.ts       own shelf: list, get, create, update, delete
    │   ├── public.ts      public shelf of any user
    │   └── types.ts       TypeScript shapes of API responses
    ├── auth/
    │   ├── AuthContext.ts   useAuth() hook
    │   ├── AuthProvider.tsx holds the logged-in user for the whole app
    │   └── guards.tsx       RequireAuth / GuestOnly route wrappers
    ├── components/        AppHeader, SharePanel, BookCover, StarPicker, Stars, Logo
    └── pages/
        ├── AuthPage.tsx         /login, /register
        ├── MyShelfPage.tsx      /shelf
        ├── BookFormPage.tsx     /shelf/new, /shelf/:id/edit
        ├── PublicShelfPage.tsx  /u/:username (no login needed)
        └── NotFoundPage.tsx
```

First-time setup and run (third terminal; database and backend must be running):

```powershell
cd D:\bookshelf\frontend
npm install
npm run dev
```

Open http://localhost:5173. The browser only talks to port 5173; the dev
server forwards `/api/*` to the backend on port 8000.

| Script            | Purpose                                         |
|-------------------|-------------------------------------------------|
| `npm run dev`     | dev server with hot reload                      |
| `npm run build`   | type-check, then production bundle into `dist/` |
| `npm run lint`    | static checks (oxlint)                          |

## Production build (one container)

In production there is no Vite dev server. One image builds the React app and
runs FastAPI, which serves both the pages and `/api` from a single origin.

| Variable       | Purpose                                                    |
|----------------|------------------------------------------------------------|
| `DATABASE_URL` | hosted PostgreSQL connection string (replaces `POSTGRES_*`) |
| `JWT_SECRET`   | token signing key, 32+ characters                          |
| `COOKIE_SECURE`| `true` on HTTPS (image default)                            |
| `FRONTEND_DIST`| folder with the built frontend (set by the image)          |
| `PORT`         | port to listen on (set by most hosts; default 8000)        |

Rehearse it locally against the development database:

```powershell
cd D:\bookshelf
docker compose --profile prod up --build app
```

Then open http://localhost:8080 (stop with Ctrl+C). On start the container
applies pending migrations, then serves the site.

## Deployment (Render + Neon)

- Database: Neon PostgreSQL (direct connection string, not the `-pooler` one,
  because the container also runs migrations with it).
- App: Render web service built from `Dockerfile`, described by `render.yaml`.
- Secrets live only in the Render dashboard: `DATABASE_URL` is pasted there,
  `JWT_SECRET` is generated by Render.
- Every push to `main` triggers a new build and deploy.
- Free plan: the service sleeps after 15 idle minutes; the first request
  after that takes about a minute.

## API so far

| Method | Path               | Auth   | Purpose                               |
|--------|--------------------|--------|---------------------------------------|
| GET    | /api/live          | none   | process is up (no database call)      |
| GET    | /api/health        | none   | API can reach the database            |
| POST   | /api/auth/register | none   | create account, sets session cookie   |
| POST   | /api/auth/login    | none   | verify password, sets session cookie  |
| POST   | /api/auth/logout   | none   | clears session cookie                 |
| GET    | /api/auth/me       | cookie | the logged-in user                    |
| PATCH  | /api/auth/me       | cookie | switch the shelf public / hidden      |
| GET    | /api/books         | cookie | own shelf, paged (?limit=&offset=)    |
| POST   | /api/books         | cookie | add a book (`status`: reading/finished) |
| GET    | /api/books/{id}    | cookie | one own entry                         |
| PATCH  | /api/books/{id}    | cookie | edit sent fields; null clears a field |
| DELETE | /api/books/{id}    | cookie | remove an entry                       |
| GET    | /api/users/{username}/shelf | none | public shelf: title, author, rating, finish date |

The session is a signed JWT stored in an httpOnly, SameSite=Lax cookie.
Book endpoints only ever touch the caller's own entries; another user's
entry id answers 404, the same as an id that does not exist.
The public shelf never returns email or notes; a hidden shelf answers 404,
the same as an unknown username.

Each book has a `status`: `finished` (default) or `reading` ("Ongoing" in the
UI). A book being read has no finish date; the database enforces this. Shelves
list books being read first, and report `finished_count` and `reading_count`.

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
- [x] Step 4 - authentication
- [x] Step 5 - shelf CRUD
- [x] Step 6 - public shelf endpoint
- [x] Step 7 - frontend skeleton (sign in, create account, read-only shelf)
- [x] Step 8 - frontend shelf pages (add, edit, delete, public page, visibility)
- [ ] Step 9 - hardening
- [x] Step 10 - deployment (Render + Neon)
