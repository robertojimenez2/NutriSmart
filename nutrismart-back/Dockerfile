FROM ghcr.io/astral-sh/uv:0.12.6 AS uv

FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

RUN groupadd --system --gid 10001 nutrismart \
    && useradd --system --uid 10001 --gid nutrismart --home-dir /app nutrismart

COPY --from=uv /uv /uvx /bin/
COPY pyproject.toml uv.lock README.md alembic.ini ./
COPY src ./src
COPY migrations ./migrations

RUN uv sync --frozen --no-dev \
    && chown -R nutrismart:nutrismart /app

USER nutrismart:nutrismart

EXPOSE 8000

# La IP del navegador se acepta en la aplicación solo cuando el BFF presenta
# BFF_SHARED_SECRET. No confíes en X-Forwarded-For a nivel de Uvicorn.
CMD ["sh", "-c", "exec uvicorn nutrismart_back.main:app --host 0.0.0.0 --port \"${PORT:-8000}\""]
