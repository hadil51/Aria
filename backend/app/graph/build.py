from langgraph.graph import END, START, StateGraph

from app.graph.edges import route_after_retrieve
from app.graph.nodes import generate_node, retrieve_node
from app.graph.state import AriaState


def build_graph(checkpointer=None):
    graph = StateGraph(AriaState)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("generate", generate_node)
    graph.add_edge(START, "retrieve")
    graph.add_conditional_edges(
        "retrieve",
        route_after_retrieve,
        {
            "generate": "generate",
            "rewrite": "generate",
        },
    )
    graph.add_edge("generate", END)
    return graph.compile(checkpointer=checkpointer)
