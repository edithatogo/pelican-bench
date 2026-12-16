# Supply an immutable base at build time, for example:
# docker build --build-arg PYTHON_IMAGE=python:3.14-slim@sha256:<digest> \
#   -f envs/pelican-canvas-openenv/Dockerfile .
# Prepare the locked requirements and tagged/identified wheel as documented.
ARG PYTHON_IMAGE
FROM ${PYTHON_IMAGE}
WORKDIR /app
COPY artifacts/canvas-image/runtime-requirements.txt /tmp/runtime-requirements.txt
COPY artifacts/canvas-image/*.whl /tmp/distributions/
COPY envs/pelican-canvas-openenv/app.py ./app.py
RUN python -m pip install --no-cache-dir --require-hashes --no-deps -r /tmp/runtime-requirements.txt \
    && set -- /tmp/distributions/*.whl && test "$#" -eq 1 \
    && python -m pip install --no-cache-dir --no-deps "$1"
CMD ["python", "-c", "from app import environment; print(environment.reset())"]
