# Build từ gốc repo: docker build -f product/api/Dockerfile .
FROM ghcr.io/astral-sh/uv:0.11.10 AS uv
FROM python:3.11-slim
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never PYTHONUNBUFFERED=1 BIDNEXUS_DEMO_DIR=/app/demo
COPY pyproject.toml uv.lock ./
COPY contracts/pyproject.toml ./contracts/
COPY ai/pyproject.toml ./ai/
COPY decision/pyproject.toml ./decision/
COPY product/api/pyproject.toml ./product/api/
RUN uv sync --locked --package bidnexus-api --no-dev --no-install-workspace
COPY contracts/src ./contracts/src
COPY ai/src ./ai/src
COPY decision/src ./decision/src
COPY product/api/src ./product/api/src
COPY data/synthetic/demo-cases.json data/synthetic/generated-demo.json ./demo/
RUN uv sync --locked --package bidnexus-api --no-dev --no-editable \
    && useradd --system --uid 10001 --no-create-home bidnexus
USER 10001
EXPOSE 8000
CMD ["/app/.venv/bin/uvicorn", "bidnexus_api.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
