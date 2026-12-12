FROM python:3.12.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.7 /uv /uvx /bin/
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 UV_LINK_MODE=copy
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-dev --no-install-project
COPY src/ ./src/
RUN uv sync --locked --no-dev
RUN uv pip install --python /app/.venv/bin/python --index-url https://download.pytorch.org/whl/cpu torch==2.6.0
RUN uv pip install --python /app/.venv/bin/python sentence-transformers==3.4.1 opentelemetry-sdk==1.31.1 opentelemetry-exporter-otlp-proto-http==1.31.1
ENV PATH="/app/.venv/bin:$PATH"
CMD ["uvicorn", "mlops.api:app", "--host", "0.0.0.0", "--port", "8000"]
