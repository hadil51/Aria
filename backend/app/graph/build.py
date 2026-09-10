from langgraph.graph import END, START, StateGraph

from app.graph.edges import route_after_grade, route_after_input
from app.graph.nodes import (
    generate_node,
    grade_node,
    input_filter_node,
    output_filter_node,
    retrieve_node,
    rewrite_node,
    tools_node,
)
from app.graph.state import AriaState


def build_graph(checkpointer=None):
    graph = StateGraph(AriaState)
    graph.add_node("input_filter", input_filter_node)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("grade", grade_node)
    graph.add_node("rewrite", rewrite_node)
    graph.add_node("tools", tools_node)
    graph.add_node("generate", generate_node)
    graph.add_node("output_filter", output_filter_node)

    graph.add_edge(START, "input_filter")
    graph.add_conditional_edges(
        "input_filter",
        route_after_input,
        {
            "retrieve": "retrieve",
            "output_filter": "output_filter",
        },
    )
    graph.add_edge("retrieve", "grade")
    graph.add_conditional_edges(
        "grade",
        route_after_grade,
        {
            "generate": "generate",
            "rewrite": "rewrite",
            "tools": "tools",
        },
    )
    graph.add_edge("rewrite", "retrieve")
    graph.add_edge("tools", "generate")
    graph.add_edge("generate", "output_filter")
    graph.add_edge("output_filter", END)
    return graph.compile(checkpointer=checkpointer)
