import logging
from graph.state import ArchMindState

logger = logging.getLogger("archmind.vector_rag")

async def vector_rag_node(state: ArchMindState) -> ArchMindState:
    try:
        from main import chroma_client
    except ImportError:
        logger.warning("Could not import chroma_client from main")
        state["vector_results"] = []
        return state
        
    if not chroma_client:
        logger.warning("ChromaDB client unavailable")
        state["vector_results"] = []
        return state
        
    try:
        results = await chroma_client.similarity_search(state["question"], n_results=5)
        
        state["vector_results"] = []
        if "citations" not in state:
            state["citations"] = []
            
        for r in results:
            if getattr(r, 'distance', 1.0) < 0.8:
                state["vector_results"].append(r.model_dump())
                state["citations"].append({
                    "source": "vector",
                    "reference": getattr(r, 'chunk_id', 'unknown'),
                    "confidence_score": getattr(r, 'confidence_score', 0.0)
                })
                
        if not state["vector_results"]:
            logger.warning("No relevant vector results found.")
            
    except Exception as e:
        logger.error("Vector search failed: %s", str(e))
        state["vector_results"] = []
        
    return state
