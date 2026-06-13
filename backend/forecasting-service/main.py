from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
import os
import json
import logging
from datetime import datetime
from neo4j import AsyncGraphDatabase
import uuid

from queries.cypher_queries import SERVICES_WITH_METRICS_QUERY, SNAPSHOT_HISTORY_QUERY, DEBT_SNAPSHOT_HISTORY_QUERY
from scorers.churn_analyzer import ChurnAnalyzer, GIT_AVAILABLE
from scorers.size_drift import SizeDriftAnalyzer
from scorers.defect_density import DefectDensityAnalyzer
from scorers.debt_scorer import DebtScorer, ServiceDebtScore, ServiceMetrics
from forecasters.linear_forecaster import LinearForecaster, ForecastResult

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="ArchMind Forecasting Service")

neo4j_uri = os.getenv("NEO4J_URI", "bolt://neo4j:7687")
neo4j_user = os.getenv("NEO4J_USER", "neo4j")
neo4j_password = os.getenv("NEO4J_PASSWORD", "archmind-local")

driver = AsyncGraphDatabase.driver(neo4j_uri, auth=(neo4j_user, neo4j_password))

class HeatmapSummary(BaseModel):
    critical_count: int       # debt_score >= 0.7
    warning_count: int        # debt_score >= 0.4
    healthy_count: int        # debt_score < 0.4
    highest_debt_service: str
    average_debt_score: float
    git_available: bool

class DebtHeatmapResult(BaseModel):
    computed_at: datetime
    workspace_path: str
    services: list[ServiceDebtScore]
    summary: HeatmapSummary

class SnapshotRequest(BaseModel):
    workspace_path: str

class Neo4jClient:
    async def execute_query(self, query: str, parameters: dict = None):
        async with driver.session() as session:
            result = await session.run(query, parameters or {})
            return [dict(record) async for record in result]

client = Neo4jClient()

# Initialize scorers
churn_analyzer = ChurnAnalyzer()
size_drift_analyzer = SizeDriftAnalyzer()
defect_analyzer = DefectDensityAnalyzer()
debt_scorer = DebtScorer(churn_analyzer, size_drift_analyzer, defect_analyzer)
linear_forecaster = LinearForecaster()

@app.on_event("startup")
async def startup():
    if not GIT_AVAILABLE:
        logger.warning("Git not available in environment. Scores will be based on structural metrics only.")

@app.on_event("shutdown")
async def shutdown():
    await driver.close()

@app.get("/health")
async def health_check():
    try:
        async with driver.session() as session:
            await session.run("RETURN 1")
        return {"status": "ok", "neo4j_connected": True, "git_available": GIT_AVAILABLE}
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {"status": "error", "neo4j_connected": False, "git_available": GIT_AVAILABLE}

async def compute_all_scores(workspace_path: str) -> list[ServiceDebtScore]:
    records = await client.execute_query(SERVICES_WITH_METRICS_QUERY)
    if not records:
        return []
        
    metrics = []
    max_coupling = 0
    for r in records:
        metric = ServiceMetrics(
            service_id=r["service_id"],
            service_name=r["service_name"],
            language=r["language"],
            fan_in=r["fan_in"],
            fan_out=r["fan_out"],
            dep_count=r["dep_count"],
            file_paths=r["file_paths"] or [],
            raw_coupling=r["raw_coupling"]
        )
        if metric.raw_coupling > max_coupling:
            max_coupling = metric.raw_coupling
        metrics.append(metric)
        
    scores = []
    for m in metrics:
        score = await debt_scorer.score_service(m, workspace_path, max_coupling)
        scores.append(score)
        
    return scores

@app.get("/debt/heatmap", response_model=DebtHeatmapResult)
async def get_debt_heatmap(workspace_path: str = Query(...)):
    try:
        logger.info(f"Analyzing git history for {workspace_path}")
        scores = await compute_all_scores(workspace_path)
        logger.info(f"DebtScorer: scores computed for {len(scores)} services")
        
        critical_count = sum(1 for s in scores if s.debt_score >= 0.7)
        warning_count = sum(1 for s in scores if 0.4 <= s.debt_score < 0.7)
        healthy_count = sum(1 for s in scores if s.debt_score < 0.4)
        
        highest_debt_service = max(scores, key=lambda x: x.debt_score).service_name if scores else ""
        avg_score = sum(s.debt_score for s in scores) / len(scores) if scores else 0.0
        
        summary = HeatmapSummary(
            critical_count=critical_count,
            warning_count=warning_count,
            healthy_count=healthy_count,
            highest_debt_service=highest_debt_service,
            average_debt_score=avg_score,
            git_available=GIT_AVAILABLE
        )
        
        return DebtHeatmapResult(
            computed_at=datetime.now(),
            workspace_path=workspace_path,
            services=scores,
            summary=summary
        )
    except Exception as e:
        logger.error(f"Heatmap error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/debt/forecast", response_model=list[ForecastResult])
async def get_debt_forecast(workspace_path: str = Query(...)):
    try:
        # Fetch debt snapshots
        records = await client.execute_query(DEBT_SNAPSHOT_HISTORY_QUERY, {"workspace_path": workspace_path})
        
        # Structure: { service_name: [(timestamp, score)] }
        history = {}
        for r in records:
            ts_str = r["timestamp"]
            ts = datetime.fromisoformat(ts_str.replace('Z', '+00:00'))
            try:
                service_scores = json.loads(r["service_scores"])
            except:
                continue
                
            for s_name, s_score in service_scores.items():
                if s_name not in history:
                    history[s_name] = []
                history[s_name].append((ts, s_score))
                
        # Get current scores to ensure we have predictions for all current services
        current_scores = await compute_all_scores(workspace_path)
        now = datetime.now()
        
        for cs in current_scores:
            if cs.service_name not in history:
                history[cs.service_name] = []
            # Append current score to history
            history[cs.service_name].append((now, cs.debt_score))
            
        forecasts = []
        for service_name, scores_history in history.items():
            result = linear_forecaster.forecast(service_name, scores_history)
            forecasts.append(result)
            
        return forecasts
    except Exception as e:
        logger.error(f"Forecast error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/debt/service/{service_id}", response_model=ServiceDebtScore)
async def get_service_debt(service_id: str, workspace_path: str = Query(...)):
    scores = await compute_all_scores(workspace_path)
    for s in scores:
        if s.service_id == service_id:
            return s
    raise HTTPException(status_code=404, detail="Service not found")

@app.post("/debt/snapshot")
async def create_debt_snapshot(req: SnapshotRequest):
    try:
        scores = await compute_all_scores(req.workspace_path)
        service_scores = {s.service_name: s.debt_score for s in scores}
        
        snapshot_id = str(uuid.uuid4())
        ts = datetime.now().isoformat()
        
        query = """
        CREATE (ds:DebtSnapshot {
            id: $id,
            timestamp: $timestamp,
            workspace_path: $workspace_path,
            service_scores: $service_scores
        })
        RETURN ds.id AS id
        """
        
        await client.execute_query(query, {
            "id": snapshot_id,
            "timestamp": ts,
            "workspace_path": req.workspace_path,
            "service_scores": json.dumps(service_scores)
        })
        
        return {"snapshot_id": snapshot_id}
    except Exception as e:
        logger.error(f"Snapshot error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
