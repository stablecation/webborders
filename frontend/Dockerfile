FROM node:22-alpine AS build
WORKDIR /app
COPY package.json yarn.lock* ./
COPY scripts ./scripts
COPY public ./public
RUN node scripts/standalone.js && yarn install --network-timeout 600000
COPY . .
RUN node scripts/standalone.js
ARG REACT_APP_BACKEND_URL
ARG REACT_APP_REPOSITORY_URL=
ENV REACT_APP_BACKEND_URL=$REACT_APP_BACKEND_URL \
    REACT_APP_REPOSITORY_URL=$REACT_APP_REPOSITORY_URL \
    GENERATE_SOURCEMAP=false \
    DISABLE_EMERGENT_OVERLAY=true
RUN test -n "$REACT_APP_BACKEND_URL" && yarn build

FROM nginxinc/nginx-unprivileged:1.27-alpine
# Rendered at start-up; only ${WB_*} variables are substituted, nginx's own $variables are left alone.
ENV NGINX_ENVSUBST_FILTER=^WB_ \
    WB_BACKEND_HOSTPORT=backend:8001
COPY nginx.conf /etc/nginx/templates/default.conf.template
COPY nginx-security-headers.conf /etc/nginx/wb-security-headers.conf
COPY --from=build /app/build /usr/share/nginx/html
EXPOSE 8080
