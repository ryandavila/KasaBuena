# Stage 1: build the SvelteKit frontend into a static SPA (web/build).
FROM oven/bun:1.4.5 AS web
WORKDIR /web
COPY web/package.json web/bun.lock ./
RUN bun install --frozen-lockfile
COPY web/ ./
RUN bun run build

# Stage 2: Python runtime that serves the API and the built frontend.
FROM python:3.15.3-slim

WORKDIR /app

# uv handles all installs. Drop pip and its vendored dependencies.
RUN python -m pip uninstall -y pip

# Install uv
COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /bin/uv

# Install Python dependencies
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# Application code
COPY api/ ./api/
RUN uv sync --frozen --no-dev

# Built frontend from stage 1 (served by the API at /)
COPY --from=web /web/build ./web/build

EXPOSE 8080

ENV PYTHONUNBUFFERED=1 \
    KASA_HOST=0.0.0.0 \
    KASA_PORT=8080 \
    KASA_LOG_FORMAT=json

# Dependencies are installed during the build; never sync dev tools at startup.
CMD ["uv", "run", "--no-sync", "python", "-m", "api.main"]
