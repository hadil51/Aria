import json
from collections.abc import AsyncIterator
from typing import Any


def format_sse(event: str, data: Any) -> str:
    payload = json.dumps(data, ensure_ascii=False)
    return f"event: {event}\ndata: {payload}\n\n"


async def sse_event_generator(events: AsyncIterator[tuple[str, Any]]) -> AsyncIterator[str]:
    async for event_name, payload in events:
        yield format_sse(event_name, payload)
    yield format_sse("done", {"status": "complete"})
