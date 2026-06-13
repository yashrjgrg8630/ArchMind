FROM python:3.12-slim

WORKDIR /app

# Install system dependencies for tree-sitter compilation
RUN apt-get update && \
    apt-get install -y --no-install-recommends gcc g++ git && \
    rm -rf /var/lib/apt/lists/*

# Copy requirements and install dependencies first (for Docker cache)
COPY ingestion-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy shared package
COPY shared/ /app/shared/

# Copy ingestion service code
COPY ingestion-service/ /app/

EXPOSE 8001

CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
