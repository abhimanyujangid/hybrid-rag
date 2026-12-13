FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 FASTEMBED_CACHE_PATH=/app/models

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app app
COPY data data

# Downloads the embedding model and builds data/chunks.jsonl, so start-up needs no download.
RUN python -m app.ingestion.pipeline \
    && mkdir -p data/vector_store \
    && useradd --create-home rag \
    && chown -R rag /app/data /app/models

USER rag
EXPOSE 8000
CMD ["uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
