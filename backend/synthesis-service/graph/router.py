from typing import Literal
from graph.state import ArchMindState

def route_question(state: ArchMindState) -> Literal["vector_rag", "graph_rag", "both", "metrics_only"]:
    question_lower = state["question"].lower()
    
    if any(word in question_lower for word in ["fail", "break", "down", "crash", "outage"]):
        return "graph_rag"
    
    if any(word in question_lower for word in ["debt", "complexity", "coupling", "bottleneck", "refactor"]):
        return "metrics_only"
        
    if any(word in question_lower for word in ["what does", "how does", "explain", "show me"]):
        return "both"
        
    return "both"
