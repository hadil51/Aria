from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class ChatRequest(BaseModel):
    thread_id: str
    message: str


@router.post("/stream")
async def chat_stream(body: ChatRequest):
    raise NotImplementedError


@router.get("/history/{thread_id}")
async def chat_history(thread_id: str):
    raise NotImplementedError
