# One image that serves both the API and the built React app.
#
#   docker build -t bookshelf .
#
# Stage 1 needs Node only to build the frontend; the final image contains
# Python and the build output, not Node or node_modules.

# ---- Stage 1: build the frontend ----
FROM node:24-slim AS frontend
WORKDIR /build
# Dependency manifests first: this layer is rebuilt only when they change.
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---- Stage 2: runtime ----
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY --from=frontend /build/dist /app/frontend_dist

# Production defaults. Secrets (DATABASE_URL, JWT_SECRET) are NOT baked into
# the image; the host injects them as environment variables at run time.
ENV FRONTEND_DIST=/app/frontend_dist \
    COOKIE_SECURE=true

# Do not run as root inside the container.
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000
# 1. Apply any pending database migrations.
# 2. Start the server on the port the host assigns ($PORT), 8000 by default.
#    0.0.0.0: accept connections from outside the container.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
