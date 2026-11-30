FROM python:3.12-slim

LABEL org.opencontainers.image.title="webborders-agent" \
      org.opencontainers.image.description="WebBorders volunteer monitoring agent" \
      org.opencontainers.image.licenses="Apache-2.0"

RUN useradd --create-home --uid 10001 agent
WORKDIR /opt/agent
COPY pyproject.toml README.md ./
COPY webborders_agent ./webborders_agent
RUN pip install --no-cache-dir . && rm -rf /root/.cache

USER agent
ENV PYTHONUNBUFFERED=1
ENTRYPOINT ["webborders-agent"]
CMD ["run"]
