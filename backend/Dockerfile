# ============================================================
# CyberAI Backend — Production Multi-Stage Dockerfile
# Phase 4B.1: Core Containerization
# ============================================================

# --- Builder Stage ---
FROM python:3.11-slim AS builder

WORKDIR /build

# Install system compilation dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    gcc \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies into a temporary prefix directory
COPY requirements.txt .
RUN pip install --default-timeout=1000 --no-cache-dir --prefix=/install -r requirements.txt

# --- Production Runner Stage ---
FROM python:3.11-slim AS runner

# Install runtime system libraries (libpq5 for PostgreSQL, curl for healthcheck)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root system user
RUN groupadd -g 1000 cyberai && \
    useradd -u 1000 -g cyberai -m -s /bin/bash cyberai

# Copy installed dependencies from builder stage
COPY --from=builder /install /usr/local

WORKDIR /app

# Create artifacts mount directory and log directory with proper permissions
RUN mkdir -p /app/artifacts /app/logs /app/data && \
    chown -R cyberai:cyberai /app

# Copy application source code
COPY --chown=cyberai:cyberai app /app/app
COPY --chown=cyberai:cyberai alembic /app/alembic
COPY --chown=cyberai:cyberai alembic.ini /app/alembic.ini

# Environment settings
ENV PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    ENVIRONMENT=production \
    VERIFY_ARTIFACTS=true \
    PORT=8000

# Container Healthcheck (using dedicated lightweight GET /api/health/liveness)
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8000/api/health/liveness || exit 1

# Switch to non-root user
USER cyberai

EXPOSE 8000

# Production startup using Gunicorn + Uvicorn workers (configurable via WEB_CONCURRENCY)
CMD ["sh", "-c", "exec gunicorn app.main:app -w ${WEB_CONCURRENCY:-2} -k uvicorn.workers.UvicornWorker -b 0.0.0.0:8000"]
