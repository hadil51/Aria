from app.graph.state import AriaState


def route_after_retrieve(state: AriaState) -> str:
    docs = state.get("retrieved_docs") or []
    if docs:
        return "generate"
    rewrite_count = state.get("rewrite_count", 0)
    if rewrite_count < 1:
        return "rewrite"
    return "generate"
