from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessage, HumanMessage
from pydantic import BaseModel, Field

from app.streaming.sse import format_sse

router = APIRouter()


class ChatRequest(BaseModel):
    thread_id: str = Field(min_length=1)
    message: str = Field(min_length=1)


def _message_content(message: Any) -> str:
    if isinstance(message, (HumanMessage, AIMessage)):
        return str(message.content)
    if isinstance(message, dict):
        return str(message.get("content", ""))
    if hasattr(message, "content"):
        return str(message.content)
    return str(message)


def _message_role(message: Any) -> str:
    if isinstance(message, HumanMessage):
        return "user"
    if isinstance(message, AIMessage):
        return "assistant"
    if isinstance(message, dict):
        role = message.get("role") or message.get("type")
        if role in ("human", "user"):
            return "user"
        if role in ("ai", "assistant"):
            return "assistant"
        return str(role or "unknown")
    msg_type = getattr(message, "type", None)
    if msg_type == "human":
        return "user"
    if msg_type == "ai":
        return "assistant"
    return "unknown"


async def _stream_graph(request: Request, thread_id: str, message: str) -> AsyncIterator[str]:
    graph = request.app.state.graph
    config = {
        "configurable": {"thread_id": thread_id},
        "run_name": "aria_chat_turn",
        "tags": ["aria", "chat"],
        "metadata": {"thread_id": thread_id},
    }
    inputs = {
        "messages": [HumanMessage(content=message)],
        "thread_id": thread_id,
        "query": message,
        "rewrite_count": 0,
        "retrieved_docs": [],
        "graded_docs": [],
        "tool_results": [],
        "citations": [],
        "declined": False,
        "redaction_log": [],
        "audit_events": [],
        "needs_live_info": False,
    }

    yield format_sse("status", {"stage": "started"})

    final_state: dict[str, Any] = {}
    try:
        async for event in graph.astream_events(inputs, config=config, version="v2"):
            kind = event.get("event")
            if kind == "on_chat_model_stream":
                chunk = event.get("data", {}).get("chunk")
                token = ""
                if chunk is not None:
                    token = str(getattr(chunk, "content", "") or "")
                if token:
                    yield format_sse("token", {"token": token})
            elif kind == "on_chain_end" and event.get("name") == "LangGraph":
                output = event.get("data", {}).get("output") or {}
                if isinstance(output, dict):
                    final_state = output

        if not final_state:
            snapshot = await graph.aget_state(config)
            final_state = snapshot.values if snapshot else {}

        answer = final_state.get("final_answer", "")
        declined = bool(final_state.get("declined"))
        citations = final_state.get("citations") or []

        if answer and declined:
            yield format_sse("token", {"token": answer})

        yield format_sse(
            "metadata",
            {
                "declined": declined,
                "citations": citations,
                "final_answer": answer,
            },
        )
        yield format_sse("done", {"status": "complete"})
    except Exception as exc:
        yield format_sse("error", {"message": str(exc)})
        yield format_sse("done", {"status": "error"})


@router.post("/stream")
async def chat_stream(body: ChatRequest, request: Request):
    generator = _stream_graph(request, body.thread_id, body.message)
    return StreamingResponse(
        generator,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/history/{thread_id}")
async def chat_history(thread_id: str, request: Request):
    graph = request.app.state.graph
    config = {"configurable": {"thread_id": thread_id}}
    try:
        snapshot = await graph.aget_state(config)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    if not snapshot or not snapshot.values:
        return {"thread_id": thread_id, "messages": []}

    values = snapshot.values
    messages = []
    for msg in values.get("messages") or []:
        role = _message_role(msg)
        if role not in ("user", "assistant"):
            continue
        messages.append({"role": role, "content": _message_content(msg)})

    return {
        "thread_id": thread_id,
        "messages": messages,
        "citations": values.get("citations") or [],
        "declined": bool(values.get("declined")),
    }
