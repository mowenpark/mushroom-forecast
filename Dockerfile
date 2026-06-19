# Multi-stage Dockerfile for minimal image size

# Stage 1: Builder
FROM python:3.11-slim as builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Stage 2: Runtime
FROM python:3.11-slim

WORKDIR /app

# Install runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN useradd -m -u 1000 appuser

# Copy Python dependencies from builder into appuser's home. Leave files
# root-owned and world-readable (pip --user installs files 0644/0755 by
# default) so the appuser process can import and execute them but cannot
# overwrite them — a runtime RCE on appuser then can't tamper with deps.
COPY --from=builder /root/.local /home/appuser/.local

# Copy application code root-owned for the same defense-in-depth reason.
COPY app ./app
COPY alembic ./alembic
COPY alembic.ini .
COPY scripts ./scripts

# Make sure scripts in .local are usable. PYTHONPATH lets scripts run
# from subdirectories (e.g. `python scripts/seed_species.py`) import the
# `app` package the same way uvicorn does.
ENV PATH=/home/appuser/.local/bin:$PATH \
    PYTHONPATH=/app

# Models dir is intentionally writable at runtime (trained models land here).
RUN mkdir -p /app/models && chown -R appuser:appuser /app/models

USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Expose port
EXPOSE 8000

# Run application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
