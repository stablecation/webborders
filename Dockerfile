# Render single-service image: build the frontend, then serve it with FastAPI.
# The original backend/Dockerfile and frontend/Dockerfile still support Docker Compose.
FROM node:22-alpine AS frontend-build
WORKDIR /app
COPY frontend/package.json frontend/yarn.lock* ./
COPY frontend/scripts ./scripts
COPY frontend/public ./public
RUN node scripts/standalone.js && yarn install --network-timeout 600000
COPY frontend/ .
RUN node scripts/standalone.js
ENV REACT_APP_BACKEND_URL="" \
    REACT_APP_REPOSITORY_URL=https://github.com/stablecation/webborders \
    GENERATE_SOURCEMAP=false \
    INLINE_RUNTIME_CHUNK=false \
    DISABLE_EMERGENT_OVERLAY=true
RUN yarn build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    WEBBORDERS_FRONTEND_DIR=/srv/webborders/frontend/build
RUN useradd --create-home --uid 10001 webborders
WORKDIR /srv/webborders
COPY backend/requirements.app.txt backend/requirements.app.txt
RUN pip install -r backend/requirements.app.txt
COPY LICENSE README.md CONTRIBUTING.md CODE_OF_CONDUCT.md SECURITY.md ARCHITECTURE.md ROADMAP.md ./
COPY docs ./docs
COPY agent ./agent
COPY backend ./backend
COPY --from=frontend-build /app/build ./frontend/build
USER webborders
WORKDIR /srv/webborders/backend
EXPOSE 10000
CMD ["sh", "-c", "exec uvicorn server:app --host 0.0.0.0 --port \"${PORT:-10000}\" --workers 1 --no-server-header --no-proxy-headers"]
