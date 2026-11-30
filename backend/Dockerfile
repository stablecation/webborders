# Build context: repository root (see docker-compose.yml)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN useradd --create-home --uid 10001 webborders
WORKDIR /srv/webborders

COPY backend/requirements.app.txt backend/requirements.app.txt
RUN pip install -r backend/requirements.app.txt

COPY LICENSE README.md CONTRIBUTING.md CODE_OF_CONDUCT.md SECURITY.md ARCHITECTURE.md ROADMAP.md ./
COPY docs ./docs
COPY agent ./agent
COPY backend ./backend

USER webborders
WORKDIR /srv/webborders/backend
EXPOSE 8001

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8001/api/v1/health', timeout=4)" || exit 1

CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8001", "--no-server-header", "--no-proxy-headers"]
