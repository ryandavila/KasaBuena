# Stage 1: build the SvelteKit frontend into a static SPA (web/build).
# TypeScript 7's compiler API needs Node for SvelteKit sync. Bun installs the lockfile.
FROM node:26-slim AS web
COPY --from=oven/bun:1.4.5 /usr/local/bin/bun /usr/local/bin/bun
WORKDIR /web
COPY web/package.json web/bun.lock ./
RUN bun install --frozen-lockfile
COPY web/ ./
RUN bun run build

# Use the same interpreter and filesystem paths for the venv and runtime.
FROM python:3.15.3-slim AS base

WORKDIR /app

# uv handles all installs. Drop pip and its vendored dependencies.
RUN python -m pip uninstall -y pip

FROM base AS dependencies
COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /bin/uv

# Install Python dependencies
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# Application code
COPY api/ ./api/
RUN uv sync --frozen --no-dev

# Only copy runtime files. Leave uv, its caches and the toolchain behind.
FROM base AS runtime
COPY --from=dependencies /app/.venv /app/.venv
COPY api/ ./api/
RUN install -d -o 1000 -g 1000 data logs
USER 1000:1000
COPY --from=web /web/build ./web/build

EXPOSE 8080

ENV PATH="/app/.venv/bin:${PATH}" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    KASA_HOST=0.0.0.0 \
    KASA_PORT=8080 \
    KASA_LOG_FORMAT=json

CMD ["python", "-m", "api.main"]
