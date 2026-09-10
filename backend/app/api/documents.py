from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.rag.retriever import ingest_directory

router = APIRouter()


class IngestRequest(BaseModel):
    source_dir: str | None = None
    reset: bool = True


@router.post("/ingest")
async def ingest_documents(body: IngestRequest | None = None):
    try:
        payload = body or IngestRequest()
        result = ingest_directory(source_dir=payload.source_dir, reset=payload.reset)
        return {"status": "ok", **result}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
