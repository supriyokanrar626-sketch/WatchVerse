# WatchVerse backend — FastAPI + SQLModel.
# Local default DB is SQLite; docker compose sets DATABASE_URL to the Postgres service.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /srv/watchverse

# Install dependencies first so code edits don't invalidate this layer.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# App code, Jinja templates, vendored offline assets (Tailwind, fonts, icons, images).
COPY app ./app

EXPOSE 8000

# Single worker: the demo keeps a per-process Ollama circuit breaker, and the
# SQLite fallback (image run without DATABASE_URL) is a single local file.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
