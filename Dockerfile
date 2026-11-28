FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_ROOT_USER_ACTION=ignore \
    OPENBLAS_NUM_THREADS=1 \
    OMP_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 \
    NUMEXPR_NUM_THREADS=1 \
    MODEL_CACHE_SIZE=4

WORKDIR /app
COPY backend/requirement.txt backend/requirement.txt
# The pip cache lives in a BuildKit cache mount, so the downloaded wheels never
# land in an image layer and a rebuild reuses them instead of refetching.
# `pip`, `setuptools`, and `wheel` are removed afterwards: nothing in the
# running service installs packages, and they are dead weight in the image.
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r backend/requirement.txt \
    && pip uninstall -y pip setuptools wheel \
    && useradd --create-home --uid 10001 appuser

COPY --chown=appuser:appuser backend/src backend/src
COPY --chown=appuser:appuser backend/models backend/models

USER appuser
WORKDIR /app/backend/src
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import os, urllib.request; port = os.getenv('PORT', '8000'); urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=3)" || exit 1

CMD ["sh", "-c", "exec uvicorn server:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
