from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.graph.nodes import get_llm


class GradeResult(BaseModel):
    relevant: bool = Field(description="Whether the document chunk is relevant to the question")
    reason: str = Field(description="Short reason for the relevance decision")


GRADE_SYSTEM = """You grade retrieved document chunks for a customer support agent.
Return whether the chunk contains information that helps answer the user question.
Be strict: mark relevant only if the chunk directly supports an answer."""


def grade_chunk(query: str, chunk_content: str) -> GradeResult:
    llm = get_llm(temperature=0.0, streaming=False).with_structured_output(GradeResult)
    result = llm.invoke(
        [
            SystemMessage(content=GRADE_SYSTEM),
            HumanMessage(
                content=f"Question: {query}\n\nChunk:\n{chunk_content}\n\nIs this chunk relevant?"
            ),
        ]
    )
    if isinstance(result, GradeResult):
        return result
    return GradeResult(
        relevant=bool(getattr(result, "relevant", False)),
        reason=str(getattr(result, "reason", "")),
    )


def grade_documents(query: str, docs: list[dict]) -> list[dict]:
    graded: list[dict] = []
    for doc in docs:
        verdict = grade_chunk(query, doc.get("content", ""))
        if verdict.relevant:
            graded.append({**doc, "grade_reason": verdict.reason})
    return graded
