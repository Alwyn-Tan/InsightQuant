# Backend Dockerfile
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_DEFAULT_TIMEOUT=180 \
    PIP_RETRIES=10 \
    PIP_RESUME_RETRIES=10 \
    DEBIAN_FRONTEND=noninteractive

# Install system dependencies with retries
RUN set -eux; \
    sed -i 's|http://deb.debian.org|https://deb.debian.org|g' \
    /etc/apt/sources.list.d/debian.sources; \
    apt-get -o Acquire::Retries=5 update; \
    apt-get -o Acquire::Retries=5 install -y --no-install-recommends \
    gcc \
    libpq-dev; \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY insightquant/backend/pyproject.toml \
    insightquant/backend/requirements.txt \
    ./

# Install Python dependencies with retries
RUN python -m pip install \
    --timeout 180 \
    --retries 10 \
    --upgrade pip && \
    python -m pip install \
    --timeout 180 \
    --retries 10 \
    --resume-retries 10 \
    -r requirements.txt

COPY insightquant/backend/ ./

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]