from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_mistralai import ChatMistralAI

from app.config import settings
from app.graph.state import AriaState
from app.rag.retriever import retrieve_similar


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


def get_llm(temperature: float = 0.0) -> ChatMistralAI:
    return ChatMistralAI(
        model=settings.mistral_model,
        api_key=settings.mistral_api_key,
        temperature=temperature,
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


def retrieve_node(state: AriaState) -> dict[str, Any]:
    query = _latest_user_text(state)
    docs = retrieve_similar(query)
    return {
        "query": query,
        "retrieved_docs": docs,
        "rewrite_count": state.get("rewrite_count", 0),
    }


def generate_node(state: AriaState) -> dict[str, Any]:
    docs = state.get("graded_docs") or state.get("retrieved_docs") or []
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
    response = llm.invoke(
        [
            SystemMessage(content=GENERATE_SYSTEM),
            HumanMessage(
                content=f"Question: {query}\n\nContext:\n{context}\n\nAnswer grounded in the context:"
            ),
        ]
    )
    answer = str(response.content).strip()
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
