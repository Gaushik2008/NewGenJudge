FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
# ClamAV scans uploads, Tesseract reads images, DejaVu gives the PDF report the rupee sign.
RUN apt-get update && apt-get install -y --no-install-recommends clamav tesseract-ocr fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/* && (freshclam || true)
WORKDIR /app
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev
COPY alembic.ini ./
COPY apps/api apps/api
COPY apps/worker apps/worker
COPY packages packages
COPY infrastructure/migrations infrastructure/migrations
COPY legal_data legal_data
COPY scripts scripts
ENV PYTHONPATH=/app/packages:/app/apps/api:/app/apps/worker NGJ_ENV=production NGJ_STORAGE_DIR=/data/storage
RUN useradd --system --uid 10001 ngj && mkdir -p /data/storage && chown -R ngj /data
USER ngj
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1
# Migrate, load the public legal corpus, then serve.
CMD ["sh", "-c", "uv run --no-sync alembic upgrade head && uv run --no-sync python scripts/load_legal_data.py && uv run --no-sync uvicorn ngj_api.main:app --host 0.0.0.0 --port 8000"]
