# ==============================================================================
# Stage 1: Builder
# Installs Python dependencies into an isolated virtual environment (/opt/venv).
# Any build-time tools stay in this stage and are NOT copied into the final image.
# ==============================================================================
FROM python:3.11-slim AS builder

# Prevent Python from writing .pyc files and buffer stdout/stderr for clean logs
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /build

# Create a virtual environment inside /opt/venv
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy only requirements.txt first so Docker caches installed packages
# until requirements.txt changes
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt


# ==============================================================================
# Stage 2: Runtime
# Copies only the pre-built /opt/venv and application code into a slim image.
# ==============================================================================
FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app

# Create a non-root user for better container security
RUN addgroup --system appgroup \
    && adduser --system --ingroup appgroup appuser

# Copy the installed Python packages from the builder stage
COPY --from=builder /opt/venv /opt/venv

# Copy the Django project files into the container
COPY --chown=appuser:appuser . .

# Collect static files (CSS, JS, Admin assets, logos) for WhiteNoise to serve.
# We pass temporary build-only env vars because collectstatic does not need a live DB.
RUN DJANGO_DEBUG=False \
    DJANGO_SECRET_KEY=build-time-placeholder-secret-key \
    python manage.py collectstatic --noinput

# Ensure the media directory exists and is writable by appuser
RUN mkdir -p /app/media && chown -R appuser:appuser /app/media /app/staticfiles

# Switch away from root to our non-root user
USER appuser

# Document that the app listens on port 8000
EXPOSE 8000

# Run Gunicorn (production WSGI server) on port 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "60"]
