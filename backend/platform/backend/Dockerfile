FROM ghcr.io/astral-sh/uv:0.11.10 AS uv
FROM python:3.11-slim
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never PYTHONUNBUFFERED=1 BIDNEXUS_DEMO_DIR=/app/demo
COPY backend/full-stack/backend/pyproject.toml backend/full-stack/backend/uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY backend/full-stack/backend/src ./src
COPY data/synthetic/demo-cases.json data/synthetic/generated-demo.json ./demo/
RUN uv sync --locked --no-dev --no-editable \
    && useradd --system --uid 10001 --no-create-home bidnexus
USER 10001
EXPOSE 8000
CMD ["/app/.venv/bin/uvicorn", "bidnexus.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
