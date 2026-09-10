from typing import Any

from app.rag.retriever import retrieve_similar


def document_lookup(query: str, top_k: int = 3) -> dict[str, Any]:
    docs = retrieve_similar(query, top_k=top_k)
    if not docs:
        return {"tool": "document_lookup", "result": "No matching documents found."}
    lines = []
    for doc in docs:
        lines.append(
            f"{doc.get('source')} (p. {doc.get('page')}): {doc.get('content', '')[:400]}"
        )
    return {"tool": "document_lookup", "result": "\n\n".join(lines)}
