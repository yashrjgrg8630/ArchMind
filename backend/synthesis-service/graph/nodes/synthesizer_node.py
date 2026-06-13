import logging
from graph.state import ArchMindState
from prompts.synthesizer_prompt import SYNTHESIZER_PROMPT, GRAPH_ONLY_TEMPLATE
from shared.ollama_client import OllamaUnavailableError

logger = logging.getLogger("archmind.synthesizer")

async def synthesizer_node(state: ArchMindState) -> ArchMindState:
    try:
        from main import ollama_client
    except ImportError:
        state["error"] = "Internal Error: Could not import ollama_client"
        return state
        
    vector_res = state.get("vector_results", [])
    vector_context = "\n".join([f"Chunk {r.get('chunk_id')}: {r.get('text')}" for r in vector_res])
    graph_context = str(state.get("graph_results", {}).get("results", []))
    metrics_context = str(state.get("graph_metrics", {}))
    import datetime
    current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    prompt = SYNTHESIZER_PROMPT.format(
        graph_context=graph_context,
        vector_context=vector_context,
        metrics_context=metrics_context,
        question=state["question"],
        current_time=current_time
    )
    
    has_vector = len(vector_res) > 0
    has_graph = len(state.get("graph_results", {}).get("results", [])) > 0
    
    state["fallback_mode"] = False
    
    try:
        answer = await ollama_client.generate(prompt)
        state["answer"] = answer
        
        if has_vector and has_graph:
            state["confidence"] = 0.9
        elif has_graph:
            state["confidence"] = 0.75
        elif has_vector:
            state["confidence"] = 0.65
        else:
            state["error"] = "No architectural evidence found for the question."
            state["confidence"] = 0.0
            
    except OllamaUnavailableError as e:
        state["fallback_mode"] = True
        logger.warning("Ollama unavailable, entering fallback mode")
        
        if has_graph or state.get("graph_metrics"):
            state["answer"] = GRAPH_ONLY_TEMPLATE.format(
                graph_summary=graph_context,
                metrics_summary=metrics_context
            )
            state["confidence"] = 0.75
        else:
            state["error"] = "Ollama unavailable and no graph metrics found."
            
    return state
