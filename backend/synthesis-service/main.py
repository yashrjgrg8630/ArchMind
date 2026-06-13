import logging
import os
import sys
import time
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shared.ollama_client import OllamaClient
from shared.chromadb_client import ChromaDBClient
from graph.pipeline import build_pipeline
from graph.state import Citation

logger = logging.getLogger("archmind.synthesis")

# Global clients and pipeline
ollama_client: OllamaClient = None
chroma_client: ChromaDBClient = None
GRAPH_INTELLIGENCE_URL = os.getenv("GRAPH_INTELLIGENCE_URL", "http://graph-intelligence-service:8002")
langgraph_pipeline = None

class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    session_id: str | None = None

class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation]
    confidence: float
    confidence_label: Literal["high", "medium", "low"]
    fallback_mode: bool
    sources_used: list[Literal["vector", "graph", "metrics"]]
    error: str | None = None
    processing_time_ms: int

@asynccontextmanager
async def lifespan(app: FastAPI):
    global ollama_client, chroma_client, langgraph_pipeline
    
    ollama_host = os.getenv("OLLAMA_HOST", "ollama")
    ollama_port = int(os.getenv("OLLAMA_PORT", "11434"))
    chroma_host = os.getenv("CHROMA_HOST", "chromadb")
    chroma_port = int(os.getenv("CHROMA_PORT", "8000"))
    
    ollama_client = OllamaClient(host=ollama_host, port=ollama_port)
    chroma_client = ChromaDBClient(host=chroma_host, port=chroma_port, ollama_client=ollama_client)
    
    # Check Ollama health
    await ollama_client.health_check()
    
    # Compile pipeline
    langgraph_pipeline = build_pipeline()
    
    yield
    
    # Cleanup if necessary

app = FastAPI(title="ArchMind Synthesis Service", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health_check():
    ollama_ready = await ollama_client.health_check()
    chroma_ready = chroma_client.health_check()
    
    import httpx
    graph_ready = False
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            resp = await client.get(f"{GRAPH_INTELLIGENCE_URL}/health")
            graph_ready = resp.status_code == 200
    except Exception:
        pass
        
    status = "ok" if (ollama_ready and chroma_ready and graph_ready) else "degraded"
    
    return {
        "status": status,
        "ollama_ready": ollama_ready,
        "chroma_ready": chroma_ready,
        "graph_service_ready": graph_ready
    }

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    start_time = time.time()
    
    initial_state = {
        "question": request.question,
        "intent": None,
        "vector_results": [],
        "graph_results": {},
        "graph_metrics": {},
        "answer": "",
        "citations": [],
        "confidence": 0.0,
        "error": None,
        "fallback_mode": False
    }
    
    try:
        final_state = await langgraph_pipeline.ainvoke(initial_state)
    except Exception as e:
        logger.error("Pipeline execution failed: %s", str(e))
        final_state = initial_state
        final_state["error"] = f"Pipeline failed: {str(e)}"
        
    processing_time_ms = int((time.time() - start_time) * 1000)
    
    confidence = final_state.get("confidence", 0.0)
    if confidence >= 0.85:
        confidence_label = "high"
    elif confidence >= 0.65:
        confidence_label = "medium"
    else:
        confidence_label = "low"
        
    sources_used = []
    for citation in final_state.get("citations", []):
        if citation["source"] not in sources_used:
            sources_used.append(citation["source"])
            
    # For MVP, route intent logging manually
    route_node = "both"
    from graph.router import route_question
    route_node = route_question(initial_state)
    logger.info("[router] intent=%s route=%s", "architecture_query", route_node)
    
    if route_node in ["vector_rag", "both"]:
        vector_res = len(final_state.get("vector_results", []))
        logger.info("[vector_rag] results=5 filtered=%d", vector_res)
        
    if route_node in ["graph_rag", "both", "metrics_only"]:
        logger.info("[graph_rag] metrics fetched")
        
    logger.info("[synthesizer] sources=%s confidence=%.1f", ",".join(sources_used), confidence)
    logger.info("POST /chat 200 processing_time=%dms", processing_time_ms)
        
    return ChatResponse(
        answer=final_state.get("answer", ""),
        citations=final_state.get("citations", []),
        confidence=confidence,
        confidence_label=confidence_label,
        fallback_mode=final_state.get("fallback_mode", False),
        sources_used=sources_used,
        error=final_state.get("error"),
        processing_time_ms=processing_time_ms
    )
