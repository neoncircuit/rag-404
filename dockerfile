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

# Create necessary directories at the repository root.
RUN mkdir -p /app/models /app/data/cache /app/data/embeddings /app/data/outputs /app/data/prompts

WORKDIR /app/apps/backend-py
EXPOSE 8501

HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')" || exit 1

ENTRYPOINT ["python", "-m", "streamlit", "run", "src/app/streamlit_app.py", \
             "--server.port=8501", \
             "--server.address=0.0.0.0", \
             "--browser.gatherUsageStats=false"]
