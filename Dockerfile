FROM python:3.11-slim

ARG INSTALL_OBSERVABILITY=false

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=container \
    AUTH_MODE=demo \
    LLM_PROVIDER=mock \
    CHROMA_PERSIST_DIR=/var/lib/agent/chroma_db

WORKDIR /opt/agent
COPY pyproject.toml README.md ./
COPY app ./app
COPY data ./data
RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir . \
    && if [ "$INSTALL_OBSERVABILITY" = "true" ]; then python -m pip install --no-cache-dir ".[observability]"; fi \
    && useradd --create-home --uid 10001 appuser \
    && mkdir -p /var/lib/agent/chroma_db \
    && chown -R appuser:appuser /opt/agent /var/lib/agent

USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/ready', timeout=3)"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
