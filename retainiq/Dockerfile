FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt alembic.ini ./
COPY backend ./backend
COPY ml ./ml
COPY data ./data
RUN --mount=type=secret,id=build-ca,required=false \
    if [ -f /run/secrets/build-ca ]; then export PIP_CERT=/run/secrets/build-ca; fi; \
    pip install --no-cache-dir -r requirements.txt && \
    useradd --create-home --uid 10001 retainiq && \
    python -m ml.pipeline > /tmp/retainiq-model-eval.json
USER retainiq
CMD ["sh", "-c", "alembic upgrade head && python -m backend.seed && exec uvicorn backend.api:app --host 0.0.0.0 --port 8100"]
