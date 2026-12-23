FROM ghcr.io/astral-sh/uv:0.11.10 AS uv
FROM python:3.11-slim
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never PYTHONUNBUFFERED=1 BIDNEXUS_DEMO_DIR=/app/demo
COPY backend/pyproject.toml backend/uv.lock ./
COPY backend/ai/pyproject.toml ./ai/
COPY backend/common/pyproject.toml ./common/
COPY backend/decision-engine/pyproject.toml ./decision-engine/
COPY backend/full-stack/pyproject.toml ./full-stack/
RUN uv sync --locked --package bidnexus --no-dev --no-install-workspace
COPY backend/ai/src ./ai/src
COPY backend/common/src ./common/src
COPY backend/decision-engine/src ./decision-engine/src
COPY backend/full-stack/src ./full-stack/src
COPY data/synthetic/demo-cases.json data/synthetic/generated-demo.json ./demo/
RUN uv sync --locked --package bidnexus --no-dev --no-editable \
    && useradd --system --uid 10001 --no-create-home bidnexus
USER 10001
EXPOSE 8000
CMD ["/app/.venv/bin/uvicorn", "bidnexus.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
