# syntax=docker/dockerfile:1
FROM python:3.15-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_LINK_MODE=copy
COPY --from=ghcr.io/astral-sh/uv:0.13.8 /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project
COPY backend ./backend
COPY apps/api ./apps/api
COPY migrations ./migrations
COPY alembic.ini ./
RUN uv sync --frozen --no-dev
RUN useradd --system --uid 10001 zorvak
USER zorvak
EXPOSE 8000
CMD ["uv", "run", "--no-sync", "uvicorn", "zorvak_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
