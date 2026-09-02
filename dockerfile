FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    gcc \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml .
COPY src ./src

RUN pip install --upgrade pip \
    && pip install .

ENV PYTHONPATH=/app

# Generic, worker-agnostic entrypoint.
# The worker to run is selected at runtime via the WORKER_NAME env var.
CMD ["python", "src/worker_system/runtime.py"]