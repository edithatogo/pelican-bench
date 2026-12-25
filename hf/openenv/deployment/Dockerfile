FROM --platform=linux/amd64 ghcr.io/astral-sh/uv:0.13.15@sha256:ab9d52c317b0d865ba3b5a267641157938b68aa057ac775dc952d40bd3ecd9d5 AS resolver
FROM --platform=linux/amd64 python:3.14.11-slim-bookworm@sha256:4d84f2ac464feeb211ba2fdc3e8766446938404b01ab71b16171404119d20b85

COPY --from=resolver /uv /usr/local/bin/uv
ENV UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src:/app/hf/openenv \
    HF_HUB_OFFLINE=1 \
    HF_HUB_DISABLE_TELEMETRY=1 \
    GRADIO_ANALYTICS_ENABLED=False \
    GRADIO_TEMP_DIR=/tmp/pelican-gradio \
    DO_NOT_TRACK=1 \
    ENABLE_WEB_INTERFACE=false

WORKDIR /app
COPY . /app
RUN uv venv --python /usr/local/bin/python /opt/openenv-venv \
    && uv pip sync --python /opt/openenv-venv/bin/python --require-hashes \
        --only-binary :all: /app/runtime-requirements.txt \
    && useradd --create-home --uid 1000 --user-group --shell /usr/sbin/nologin pelican

USER 1000:1000
WORKDIR /app/hf/openenv
EXPOSE 7860
CMD ["/opt/openenv-venv/bin/python", "-B", "-m", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860", "--workers", "1", "--ws-max-size", "16384", "--log-level", "warning", "--no-access-log"]
