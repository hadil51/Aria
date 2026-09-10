FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && python -m spacy download en_core_web_sm

COPY app ./app
COPY scripts ./scripts
COPY data ./data

ENV PYTHONUNBUFFERED=1
ENV CHROMA_PERSIST_DIR=/app/data/chroma
ENV DOCS_SOURCE_DIR=/app/data/sample_docs

EXPOSE 8000

CMD ["sh", "-c", "python scripts/ingest_documents.py && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
