FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    OPENBLAS_NUM_THREADS=1 \
    OMP_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 \
    NUMEXPR_NUM_THREADS=1 \
    MODEL_CACHE_SIZE=4

WORKDIR /app
COPY backend/requirement.txt backend/requirement.txt
RUN pip install --no-cache-dir -r backend/requirement.txt \
    && useradd --create-home --uid 10001 appuser

COPY --chown=appuser:appuser backend/src backend/src
COPY --chown=appuser:appuser backend/models backend/models

USER appuser
WORKDIR /app/backend/src
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import os, urllib.request; port = os.getenv('PORT', '8000'); urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=3)" || exit 1

CMD ["sh", "-c", "exec uvicorn server:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
