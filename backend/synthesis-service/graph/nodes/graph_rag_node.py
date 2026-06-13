import logging
import httpx
from graph.state import ArchMindState

logger = logging.getLogger("archmind.graph_rag")

async def graph_rag_node(state: ArchMindState) -> ArchMindState:
    try:
        from main import GRAPH_INTELLIGENCE_URL
    except ImportError:
        logger.warning("Could not import GRAPH_INTELLIGENCE_URL from main")
        return state
        
    state["graph_results"] = {}
    state["graph_metrics"] = {}
    if "citations" not in state:
        state["citations"] = []
        
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            metrics_resp = await client.get(f"{GRAPH_INTELLIGENCE_URL}/metrics")
            if metrics_resp.status_code == 200:
                state["graph_metrics"] = metrics_resp.json()
            
            query_resp = await client.post(
                f"{GRAPH_INTELLIGENCE_URL}/query",
                json={"question": state["question"]}
            )
            if query_resp.status_code == 200:
                state["graph_results"] = query_resp.json()
                
            if "results" in state["graph_results"]:
                for r in state["graph_results"]["results"]:
                    if "service" in r:
                        state["citations"].append({
                            "source": "graph",
                            "reference": r["service"],
                            "confidence_score": 0.95
                        })
                        
    except Exception as e:
        logger.warning("Graph intelligence service unreachable: %s", str(e))
        
    return state
