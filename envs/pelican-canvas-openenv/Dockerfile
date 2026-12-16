# Reuse the Linux/amd64 resolver and Python bases qualified by hf/openenv.
FROM --platform=linux/amd64 ghcr.io/astral-sh/uv:0.13.15@sha256:ab9d52c317b0d865ba3b5a267641157938b68aa057ac775dc952d40bd3ecd9d5 AS resolver
FROM --platform=linux/amd64 python:3.14.11-slim-bookworm@sha256:8113e7fe6bf6713f1db2c837e440008dee31fa8455f28f7cc9b087044436edba

COPY --from=resolver /uv /usr/local/bin/uv
ENV UV_PYTHON_DOWNLOADS=never \
    UV_NO_CACHE=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
# Install exactly the third-party runtime closure. The first-party adapter runs
# from the copied checkout; it does not resolve a second, unlocked source build.
# No distribution version is fabricated for this transport-neutral source copy.
RUN uv export --locked --no-dev --no-emit-project --format requirements.txt \
      --output-file /tmp/runtime-requirements.txt \
    && uv pip install --system --require-hashes --only-binary=:all: \
      --requirement /tmp/runtime-requirements.txt
COPY src ./src
COPY envs/pelican-canvas-openenv/app.py ./app.py
COPY envs/pelican-canvas-openenv/smoke.py ./smoke.py
USER 65532:65532
CMD ["python", "-B", "smoke.py"]
