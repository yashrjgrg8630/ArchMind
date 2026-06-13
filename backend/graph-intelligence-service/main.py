import logging
import os
import sys
from datetime import datetime, timezone
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shared.neo4j_client import Neo4jClient
from analyzers.bottleneck_analyzer import BottleneckAnalyzer, BottleneckResult
from analyzers.spof_detector import SPOFDetector, SPOFResult
from analyzers.coupling_scorer import CouplingScorer, CouplingResult
from analyzers.cycle_detector import CycleDetector, CycleResult
from analyzers.bounded_context_checker import BoundedContextChecker, BoundedContextViolation

logger = logging.getLogger("archmind.graph_intel")

neo4j_client = Neo4jClient()

@asynccontextmanager
async def lifespan(app: FastAPI):
    await neo4j_client.connect()
    yield
    await neo4j_client.close()

app = FastAPI(title="ArchMind Graph Intelligence Service", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class GraphMetrics(BaseModel):
    computed_at: datetime
    service_count: int
    edge_count: int
    bottleneck_services: list[BottleneckResult]
    spof_services: list[SPOFResult]
    dependency_cycles: list[CycleResult]
    coupling_scores: list[CouplingResult]
    bounded_context_violations: list[BoundedContextViolation]
    overall_health_score: float

class QueryRequest(BaseModel):
    question: str

class GraphQueryResult(BaseModel):
    results: list[dict]

def compute_health_score(metrics: GraphMetrics) -> float:
    avg_coupling_score = sum(c.coupling_score for c in metrics.coupling_scores) / max(len(metrics.coupling_scores), 1)
    spof_penalty     = min(len(metrics.spof_services) * 0.1, 0.4)
    cycle_penalty    = min(len(metrics.dependency_cycles) * 0.05, 0.2)
    coupling_penalty = min(avg_coupling_score * 0.2, 0.2)
    bc_penalty       = min(len(metrics.bounded_context_violations) * 0.05, 0.2)
    return round(max(0.0, 1.0 - spof_penalty - cycle_penalty - coupling_penalty - bc_penalty), 2)

@app.get("/health")
async def health_check():
    health = await neo4j_client.health_check()
    return {
        "status": "ok" if health["connected"] else "degraded",
        "neo4j_connected": health["connected"],
        "node_count": health["node_count"]
    }

@app.get("/metrics", response_model=GraphMetrics)
async def get_metrics():
    bottlenecks = await BottleneckAnalyzer().analyze(neo4j_client)
    spofs = await SPOFDetector().detect(neo4j_client)
    cycles = await CycleDetector().detect(neo4j_client)
    coupling = await CouplingScorer().score(neo4j_client)
    bc_violations = await BoundedContextChecker().check(neo4j_client)
    
    stats = await neo4j_client.execute_read("MATCH (n) RETURN count(n) as node_count")
    edges = await neo4j_client.execute_read("MATCH ()-[r]->() RETURN count(r) as edge_count")
    
    service_count = stats[0]["node_count"] if stats else 0
    edge_count = edges[0]["edge_count"] if edges else 0
    
    metrics = GraphMetrics(
        computed_at=datetime.now(timezone.utc),
        service_count=service_count,
        edge_count=edge_count,
        bottleneck_services=bottlenecks,
        spof_services=spofs,
        dependency_cycles=cycles,
        coupling_scores=coupling,
        bounded_context_violations=bc_violations,
        overall_health_score=0.0
    )
    metrics.overall_health_score = compute_health_score(metrics)
    return metrics

@app.get("/metrics/bottlenecks", response_model=list[BottleneckResult])
async def get_bottlenecks():
    return await BottleneckAnalyzer().analyze(neo4j_client)

@app.get("/metrics/spof", response_model=list[SPOFResult])
async def get_spof():
    return await SPOFDetector().detect(neo4j_client)

@app.get("/metrics/cycles", response_model=list[CycleResult])
async def get_cycles():
    return await CycleDetector().detect(neo4j_client)

@app.get("/metrics/coupling", response_model=list[CouplingResult])
async def get_coupling():
    return await CouplingScorer().score(neo4j_client)

@app.get("/metrics/bounded-context", response_model=list[BoundedContextViolation])
async def get_bounded_context():
    return await BoundedContextChecker().check(neo4j_client)

@app.post("/query", response_model=GraphQueryResult)
async def query_graph(request: QueryRequest):
    # MVP: Hardcoded to return context matching question
    from queries.cypher_queries import GRAPH_CONTEXT_FOR_QUESTION
    results = await neo4j_client.execute_read(GRAPH_CONTEXT_FOR_QUESTION)
    return GraphQueryResult(results=results)
