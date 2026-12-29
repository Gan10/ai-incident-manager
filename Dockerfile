FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /bin/uv

WORKDIR /app

ENV UV_PYTHON_DOWNLOADS=0 \
    UV_LINK_MODE=copy \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

COPY pyproject.toml uv.lock ./

RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-dev --no-install-project

COPY src/ ./src/
COPY data/ ./data/
COPY evaluation/policy.md ./evaluation/policy.md

RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-dev

RUN useradd --create-home --uid 10001 appuser

ENV HF_HOME=/home/appuser/.cache/huggingface

USER appuser

RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2', device='cpu')"

ENV HF_HUB_OFFLINE=1

EXPOSE 8000

CMD ["uvicorn", "incident_manager.api:app", "--host", "0.0.0.0", "--port", "8000"]