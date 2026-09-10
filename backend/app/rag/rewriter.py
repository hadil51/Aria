from langchain_core.messages import HumanMessage, SystemMessage

from app.graph.nodes import get_llm


REWRITE_SYSTEM = """You rewrite customer support questions to improve document retrieval.
Produce a single alternative query that keeps the original intent but uses clearer keywords
from product, policy, pricing, shipping, warranty, or account topics.
Return only the rewritten query text."""


def rewrite_query(query: str, conversation_hint: str = "") -> str:
    llm = get_llm(temperature=0.2, streaming=False)
    hint = f"\nConversation context: {conversation_hint}" if conversation_hint else ""
    response = llm.invoke(
        [
            SystemMessage(content=REWRITE_SYSTEM),
            HumanMessage(content=f"Original question: {query}{hint}\n\nRewritten query:"),
        ]
    )
    rewritten = str(response.content).strip().strip('"')
    return rewritten or query
