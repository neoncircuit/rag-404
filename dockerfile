FROM node:24-slim AS frontend

WORKDIR /app/apps/frontend-ts
RUN npm install -g pnpm@10.28.0
COPY apps/frontend-ts/package.json apps/frontend-ts/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY apps/frontend-ts/ ./
RUN node scripts/next.mjs build

FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for llama-cpp-python
RUN apt-get update && apt-get install -y \
    build-essential \
    cmake \
    && rm -rf /var/lib/apt/lists/*

COPY apps/backend-py/requirements.txt /app/apps/backend-py/requirements.txt
RUN pip install --no-cache-dir -r /app/apps/backend-py/requirements.txt

COPY apps/backend-py/ /app/apps/backend-py/
COPY --from=frontend /app/apps/frontend-ts/out /app/apps/frontend-ts/out

# Create necessary directories at the repository root.
RUN mkdir -p /app/models /app/data/cache /app/data/embeddings /app/data/outputs /app/data/prompts

WORKDIR /app/apps/backend-py
ENV PYTHONUNBUFFERED=1
EXPOSE 8404

HEALTHCHECK --interval=10s --timeout=5s --start-period=30s --retries=12 CMD python -c "import os, urllib.request; port = os.environ.get('WEB_PORT', '8404'); urllib.request.urlopen(f'http://127.0.0.1:{port}/api/health')" || exit 1

ENTRYPOINT ["python", "-m", "api", "--container"]
