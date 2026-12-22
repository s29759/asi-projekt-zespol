# Obraz API (Sprint 4). Budujemy z głównego katalogu repo, opis w docker/README.md:
#   docker build -f docker/api.Dockerfile -t asi-api:s4 .
FROM python:3.11.17-slim-bookworm

# LightGBM (model w AutoGluonie) potrzebuje libgomp1.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Najpierw biblioteki, żeby zmiana w kodzie nie instalowała ich od nowa.
COPY constraints.txt requirements/preflight-s4.txt docker/model-requirements.txt /tmp/req/
RUN pip install --no-cache-dir \
    -r /tmp/req/preflight-s4.txt \
    -r /tmp/req/model-requirements.txt \
    -c /tmp/req/constraints.txt

COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir --no-deps . && rm -rf build

# API nie działa jako root. Model (ADR-3) podpinamy w /app/model przy starcie,
# a w /app/state montujemy wolumen na SQLite.
RUN useradd --create-home api && mkdir state && chown api:api state
USER api

ENV PYTHONUNBUFFERED=1 MODEL_PATH=/app/model PORT=8000
CMD ["sh", "-c", "exec uvicorn asi_project.api.app:app --host 0.0.0.0 --port ${PORT}"]
