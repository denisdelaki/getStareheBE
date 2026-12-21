FROM python:3.12-slim-bookworm

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install uv for fast dependency management
COPY --from=ghcr.io/astral-sh/uv:0.5.15 /uv /bin/uv

# Copy dependency specifications
COPY pyproject.toml uv.lock ./

# Install python dependencies in system environment
RUN uv pip install --system --no-cache -r pyproject.toml

# Copy project source
COPY . .

ENV PYTHONPATH="/app/backend:${PYTHONPATH}"
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

CMD ["sh", "-c", "python backend/manage.py migrate --noinput && python backend/manage.py runserver 0.0.0.0:8000"]
