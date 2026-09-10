from typing import Annotated, Any, TypedDict

from langgraph.graph.message import add_messages


class AriaState(TypedDict, total=False):
    messages: Annotated[list, add_messages]
    thread_id: str
    query: str
    retrieved_docs: list[dict[str, Any]]
    graded_docs: list[dict[str, Any]]
    rewrite_count: int
    needs_live_info: bool
    tool_results: list[dict[str, Any]]
    final_answer: str
    citations: list[dict[str, Any]]
    declined: bool
    blocked: bool
    redaction_log: list[dict[str, Any]]
    audit_events: list[dict[str, Any]]
