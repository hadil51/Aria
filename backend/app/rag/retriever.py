from functools import lru_cache
from typing import Any

import chromadb
from chromadb.api.models.Collection import Collection
from sentence_transformers import SentenceTransformer

from app.config import settings
from app.rag.ingest import DocumentChunk, load_documents


@lru_cache(maxsize=1)
def get_embedding_model() -> SentenceTransformer:
    return SentenceTransformer(settings.embedding_model)


def get_chroma_client() -> chromadb.PersistentClient:
    return chromadb.PersistentClient(path=settings.chroma_persist_dir)


def get_collection(reset: bool = False) -> Collection:
    client = get_chroma_client()
    if reset:
        try:
            client.delete_collection(settings.chroma_collection)
        except Exception:
            pass
    return client.get_or_create_collection(
        name=settings.chroma_collection,
        metadata={"hnsw:space": "cosine"},
    )


def embed_texts(texts: list[str]) -> list[list[float]]:
    model = get_embedding_model()
    vectors = model.encode(texts, show_progress_bar=False, normalize_embeddings=True)
    return [v.tolist() for v in vectors]


def upsert_chunks(chunks: list[DocumentChunk], collection: Collection | None = None) -> int:
    if not chunks:
        return 0
    coll = collection or get_collection()
    ids = [f"{c.source}::{c.page}::{c.chunk_index}" for c in chunks]
    documents = [c.content for c in chunks]
    metadatas: list[dict[str, Any]] = [
        {"source": c.source, "page": c.page, "chunk_index": c.chunk_index} for c in chunks
    ]
    embeddings = embed_texts(documents)
    batch_size = 64
    for i in range(0, len(ids), batch_size):
        coll.upsert(
            ids=ids[i : i + batch_size],
            documents=documents[i : i + batch_size],
            metadatas=metadatas[i : i + batch_size],
            embeddings=embeddings[i : i + batch_size],
        )
    return len(chunks)


def ingest_directory(source_dir: str | None = None, reset: bool = True) -> dict[str, int]:
    directory = source_dir or settings.docs_source_dir
    chunks = load_documents(directory)
    collection = get_collection(reset=reset)
    count = upsert_chunks(chunks, collection)
    return {"chunks": count, "sources": len({c.source for c in chunks})}


def retrieve_similar(query: str, top_k: int | None = None) -> list[dict[str, Any]]:
    k = top_k or settings.top_k
    collection = get_collection()
    if collection.count() == 0:
        return []
    query_embedding = embed_texts([query])[0]
    result = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(k, collection.count()),
        include=["documents", "metadatas", "distances"],
    )
    docs: list[dict[str, Any]] = []
    documents = result.get("documents") or [[]]
    metadatas = result.get("metadatas") or [[]]
    distances = result.get("distances") or [[]]
    for i, content in enumerate(documents[0]):
        meta = metadatas[0][i] if i < len(metadatas[0]) else {}
        distance = distances[0][i] if i < len(distances[0]) else None
        docs.append(
            {
                "content": content,
                "source": meta.get("source", "unknown"),
                "page": meta.get("page", 0),
                "chunk_index": meta.get("chunk_index", 0),
                "distance": distance,
            }
        )
    return docs
