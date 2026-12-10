# syntax=docker/dockerfile:1.7
# indimask HTTP API. Build from the repository root:
#   docker build -f python/Dockerfile -t indimask .
FROM python:3.12-slim AS build
WORKDIR /src
RUN pip install --no-cache-dir build==1.2.2
COPY python/ ./
RUN python -m build --wheel --outdir /dist

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    INDIMASK_HOST=0.0.0.0 INDIMASK_PORT=8080
RUN groupadd --system --gid 10001 indimask \
 && useradd --system --uid 10001 --gid indimask --no-create-home --shell /usr/sbin/nologin indimask
COPY --from=build /dist/*.whl /tmp/
RUN pip install "$(ls /tmp/indimask-*.whl)[server]" && rm -f /tmp/*.whl
USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=2).status == 200 else 1)"
ENTRYPOINT ["indimask", "serve"]
