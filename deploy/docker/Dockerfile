FROM python:3.12-slim-bookworm AS build
RUN pip install --no-cache-dir uv==0.14.0
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT=/venv
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project --extra gpu
COPY src src
COPY mcp_servers mcp_servers
COPY bench bench
RUN uv sync --frozen --no-dev --extra gpu --no-editable

FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get upgrade -y && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 10001 --no-create-home clustermedic \
    && mkdir -p /app/var && chown clustermedic /app/var
WORKDIR /app
COPY --from=build /venv /venv
COPY configs configs
COPY prompts prompts
COPY ui ui
COPY docs/runbooks docs/runbooks
COPY bench/cases bench/cases
ENV PATH=/venv/bin:$PATH CLUSTERMEDIC_ROOT=/app PYTHONUNBUFFERED=1
USER 10001
ENTRYPOINT ["clustermedic"]
