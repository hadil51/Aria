from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_mistralai import ChatMistralAI

from app.config import settings
from app.graph.state import AriaState
from app.rag.grader import grade_documents
from app.rag.retriever import retrieve_similar
from app.rag.rewriter import rewrite_query
from app.safety.audit import write_audit_event
from app.safety.filters import check_input, check_output
from app.safety.pii import redact
from app.tools.document_lookup import document_lookup
from app.tools.web_search import web_search


DECLINE_MESSAGE = (
    "I do not have enough information in the company documents to answer that. "
    "Please rephrase your question or contact support for help outside the documented scope."
)

GENERATE_SYSTEM = """You are Aria, a customer support agent.
Answer only using the provided context from company documents and tool results.
If the context is insufficient, reply with exactly this sentence:
I do not have enough information in the company documents to answer that.
Cite sources inline using [source:filename:page] when you use a document chunk.
Do not invent facts, policies, prices, or procedures that are not in the context.
Keep answers concise and practical."""

LIVE_INFO_MARKERS = (
    "current price",
    "live status",
    "right now",
    "today's",
    "real-time",
    "realtime",
    "latest news",
    "current status",
    "outage",
    "is the site down",
)


def get_llm(temperature: float = 0.0, streaming: bool = True) -> ChatMistralAI:
    return ChatMistralAI(
        model=settings.mistral_model,
        api_key=settings.mistral_api_key,
        temperature=temperature,
        streaming=streaming,
    )


def _latest_user_text(state: AriaState) -> str:
    if state.get("query"):
        return state["query"]
    for message in reversed(state.get("messages", [])):
        if isinstance(message, HumanMessage):
            return str(message.content)
        if isinstance(message, dict) and message.get("role") == "user":
            return str(message.get("content", ""))
        if hasattr(message, "type") and message.type == "human":
            return str(message.content)
    return ""


def _detect_live_info(query: str) -> bool:
    lowered = query.lower()
    return any(marker in lowered for marker in LIVE_INFO_MARKERS)


def input_filter_node(state: AriaState) -> dict[str, Any]:
    raw = _latest_user_text(state)
    thread_id = state.get("thread_id", "unknown")
    result = redact(raw)
    redaction_log = list(state.get("redaction_log") or [])
    if result.redacted:
        entry = {"stage": "input", "entities": result.entities}
        redaction_log.append(entry)
        write_audit_event(thread_id, "pii_redacted", entry)

    allowed, reason = check_input(result.text)
    if not allowed:
        write_audit_event(thread_id, "input_blocked", {"reason": reason})
        blocked_text = reason or "Request blocked."
        return {
            "query": result.text,
            "final_answer": blocked_text,
            "declined": True,
            "citations": [],
            "messages": [
                HumanMessage(content=result.text),
                AIMessage(content=blocked_text),
            ],
            "redaction_log": redaction_log,
            "blocked": True,
        }

    return {
        "query": result.text,
        "messages": [HumanMessage(content=result.text)],
        "redaction_log": redaction_log,
        "blocked": False,
        "rewrite_count": 0,
    }


def retrieve_node(state: AriaState) -> dict[str, Any]:
    query = state.get("query") or _latest_user_text(state)
    docs = retrieve_similar(query)
    return {
        "query": query,
        "retrieved_docs": docs,
        "needs_live_info": _detect_live_info(query),
        "rewrite_count": state.get("rewrite_count", 0),
    }


def grade_node(state: AriaState) -> dict[str, Any]:
    query = state.get("query") or _latest_user_text(state)
    docs = state.get("retrieved_docs") or []
    graded = grade_documents(query, docs) if docs else []
    return {"graded_docs": graded, "query": query}


def rewrite_node(state: AriaState) -> dict[str, Any]:
    original = state.get("query") or _latest_user_text(state)
    count = state.get("rewrite_count", 0) + 1
    rewritten = rewrite_query(original)
    return {
        "query": rewritten,
        "rewrite_count": count,
        "retrieved_docs": [],
        "graded_docs": [],
    }


def tools_node(state: AriaState) -> dict[str, Any]:
    query = state.get("query") or _latest_user_text(state)
    thread_id = state.get("thread_id", "unknown")
    results = [web_search(query), document_lookup(query)]
    write_audit_event(
        thread_id,
        "tools_called",
        {"tools": [r.get("tool") for r in results], "query": query},
    )
    return {"tool_results": results}


def generate_node(state: AriaState) -> dict[str, Any]:
    docs = state.get("graded_docs") or []
    tool_results = state.get("tool_results") or []
    query = state.get("query") or _latest_user_text(state)

    if not docs and not tool_results:
        return {
            "final_answer": DECLINE_MESSAGE,
            "declined": True,
            "citations": [],
            "messages": [AIMessage(content=DECLINE_MESSAGE)],
        }

    context_parts: list[str] = []
    citations: list[dict[str, Any]] = []
    for doc in docs:
        source = doc.get("source", "unknown")
        page = doc.get("page", 0)
        content = doc.get("content", "")
        context_parts.append(f"[source:{source}:{page}]\n{content}")
        citations.append({"source": source, "page": page})

    for tool in tool_results:
        name = tool.get("tool", "tool")
        context_parts.append(f"[tool:{name}]\n{tool.get('result', '')}")

    context = "\n\n".join(context_parts)
    llm = get_llm()
    messages = [
        SystemMessage(content=GENERATE_SYSTEM),
        HumanMessage(
            content=f"Question: {query}\n\nContext:\n{context}\n\nAnswer grounded in the context:"
        ),
    ]
    parts: list[str] = []
    for chunk in llm.stream(messages):
        token = chunk.content if hasattr(chunk, "content") else str(chunk)
        if token:
            parts.append(str(token))
    answer = "".join(parts).strip()
    declined = "I do not have enough information in the company documents" in answer
    unique_citations = []
    seen = set()
    for cite in citations:
        key = (cite["source"], cite["page"])
        if key not in seen:
            seen.add(key)
            unique_citations.append(cite)

    return {
        "final_answer": answer,
        "declined": declined,
        "citations": [] if declined else unique_citations,
        "messages": [AIMessage(content=answer)],
    }


def output_filter_node(state: AriaState) -> dict[str, Any]:
    answer = state.get("final_answer") or ""
    thread_id = state.get("thread_id", "unknown")
    allowed, reason = check_output(answer)
    if not allowed:
        safe = reason or "Response blocked by output filter."
        write_audit_event(thread_id, "output_blocked", {"reason": reason})
        return {
            "final_answer": safe,
            "declined": True,
            "citations": [],
            "messages": [AIMessage(content=safe)],
        }

    result = redact(answer)
    redaction_log = list(state.get("redaction_log") or [])
    if result.redacted:
        entry = {"stage": "output", "entities": result.entities}
        redaction_log.append(entry)
        write_audit_event(thread_id, "pii_redacted", entry)

    citations = state.get("citations") or []
    write_audit_event(
        thread_id,
        "turn_complete",
        {
            "redactions_applied": redaction_log,
            "tools_called": [t.get("tool") for t in (state.get("tool_results") or [])],
            "sources_cited": citations,
            "declined": bool(state.get("declined")),
            "rewrite_count": state.get("rewrite_count", 0),
        },
    )

    if result.redacted:
        return {
            "final_answer": result.text,
            "redaction_log": redaction_log,
            "messages": [AIMessage(content=result.text)],
        }
    return {"redaction_log": redaction_log}
