from app.config import settings
from app.graph.state import AriaState


def route_after_input(state: AriaState) -> str:
    if state.get("blocked"):
        return "output_filter"
    return "retrieve"


def route_after_grade(state: AriaState) -> str:
    graded = state.get("graded_docs") or []
    if graded:
        if state.get("needs_live_info"):
            return "tools"
        return "generate"
    rewrite_count = state.get("rewrite_count", 0)
    if rewrite_count < settings.max_rewrites:
        return "rewrite"
    if state.get("needs_live_info"):
        return "tools"
    return "generate"


def route_after_tools(state: AriaState) -> str:
    return "generate"
