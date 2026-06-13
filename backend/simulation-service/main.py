from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os
from neo4j import AsyncGraphDatabase

from queries.cypher_queries import ALL_SERVICES_QUERY
from simulators.blast_radius import BlastRadiusSimulator, BlastRadiusResult, NodeNotFoundError
from simulators.cascade_detector import CascadeDetector, CascadeChain
from simulators.traffic_surge import TrafficSurgeSimulator, TrafficSurgeResult
from simulators.dependency_remover import DependencyRemover, DependencyRemovalResult

app = FastAPI(title="ArchMind Simulation Service")

neo4j_uri = os.getenv("NEO4J_URI", "bolt://neo4j:7687")
neo4j_user = os.getenv("NEO4J_USER", "neo4j")
neo4j_password = os.getenv("NEO4J_PASSWORD", "archmind-local")

driver = AsyncGraphDatabase.driver(neo4j_uri, auth=(neo4j_user, neo4j_password))

class Neo4jClient:
    async def execute_query(self, query: str, parameters: dict = None):
        async with driver.session() as session:
            result = await session.run(query, parameters or {})
            return [dict(record) async for record in result]

client = Neo4jClient()

# Request schemas
class NodeRequest(BaseModel):
    node_id: str

class TrafficSurgeRequest(BaseModel):
    node_id: str
    surge_multiplier: float = 10.0

class DependencyRemovalRequest(BaseModel):
    source_id: str
    target_id: str

@app.on_event("shutdown")
async def shutdown():
    await driver.close()

@app.get("/health")
async def health_check():
    try:
        # Check connection
        async with driver.session() as session:
            result = await session.run("MATCH (n:Service) RETURN count(n) AS count")
            records = [record async for record in result]
            count = records[0]["count"] if records else 0
        return {"status": "ok", "neo4j_connected": True, "node_count": count}
    except Exception as e:
        raise HTTPException(status_code=503, detail="Neo4j unavailable")

@app.get("/services")
async def get_services():
    try:
        records = await client.execute_query(ALL_SERVICES_QUERY)
        return [{"id": r["id"], "name": r["name"]} for r in records]
    except Exception as e:
        raise HTTPException(status_code=503, detail="Neo4j unavailable")

@app.post("/simulate/blast-radius", response_model=BlastRadiusResult)
async def simulate_blast_radius(req: NodeRequest):
    try:
        simulator = BlastRadiusSimulator()
        return await simulator.simulate(client, req.node_id)
    except NodeNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=503, detail="Neo4j unavailable")

@app.post("/simulate/cascade", response_model=list[CascadeChain])
async def simulate_cascade(req: NodeRequest):
    try:
        simulator = CascadeDetector()
        return await simulator.detect(client, req.node_id)
    except Exception as e:
        raise HTTPException(status_code=503, detail="Neo4j unavailable")

@app.post("/simulate/traffic-surge", response_model=TrafficSurgeResult)
async def simulate_traffic_surge(req: TrafficSurgeRequest):
    try:
        simulator = TrafficSurgeSimulator()
        return await simulator.simulate(client, req.node_id, req.surge_multiplier)
    except Exception as e:
        raise HTTPException(status_code=503, detail="Neo4j unavailable")

@app.post("/simulate/dependency-removal", response_model=DependencyRemovalResult)
async def simulate_dependency_removal(req: DependencyRemovalRequest):
    try:
        simulator = DependencyRemover()
        return await simulator.simulate(client, req.source_id, req.target_id)
    except Exception as e:
        raise HTTPException(status_code=503, detail="Neo4j unavailable")
