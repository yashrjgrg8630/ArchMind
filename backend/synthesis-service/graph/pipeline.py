from langgraph.graph import StateGraph, END

from graph.state import ArchMindState
from graph.router import route_question
from graph.nodes.vector_rag_node import vector_rag_node
from graph.nodes.graph_rag_node import graph_rag_node
from graph.nodes.synthesizer_node import synthesizer_node

def build_pipeline():
    workflow = StateGraph(ArchMindState)

    workflow.add_node("vector_rag", vector_rag_node)
    workflow.add_node("graph_rag", graph_rag_node)
    workflow.add_node("synthesizer", synthesizer_node)

    # In LangGraph, to route from the START node directly, you can set a conditional entry point
    workflow.set_conditional_entry_point(
        route_question,
        {
            "vector_rag": "vector_rag",
            "graph_rag": "graph_rag",
            "both": "vector_rag",
            "metrics_only": "graph_rag"
        }
    )

    workflow.add_edge("vector_rag", "synthesizer")
    workflow.add_edge("graph_rag", "synthesizer")
    workflow.add_edge("synthesizer", END)

    return workflow.compile()
