FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:0.11.3 /uv /bin/uv

# Copy project files
COPY pyproject.toml uv.lock alembic.ini /app/
COPY deskconn/ /app/deskconn/
COPY alembic/ /app/alembic/

# Create default venv (.venv) and install project
RUN uv sync --locked --no-dev --no-editable

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PATH="/app/.venv/bin:${PATH}"

WORKDIR /app

COPY --from=builder /app /app

CMD ["python", "-m", "deskconn"]
