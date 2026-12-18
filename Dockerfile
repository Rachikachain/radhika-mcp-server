# Remote MCP runtime: Streamable HTTP only; stdio remains available via `radhika-mcp`.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    MCP_HOST=0.0.0.0 \
    MCP_PORT=8808

WORKDIR /app

# Build context excludes .venv, tests, caches and git metadata via .dockerignore.
COPY pyproject.toml README.md ./
COPY radhika_mcp ./radhika_mcp

RUN pip install --no-cache-dir . \
    && useradd --system --uid 65532 --no-create-home --shell /usr/sbin/nologin mcp

USER 65532:65532
EXPOSE 8808

ENTRYPOINT ["radhika-mcp-http"]
